"""Reusable event cleaning for autotag timelines.

Removes clip-overlap duplicates, same-clip repeats, coordinate loops,
stoppage passes, restart duplicates, and replay-span events. Callers receive
the cleaned list plus a structured report of how many events each reason
removed. Input events are not mutated.
"""

from __future__ import annotations

import math
import os
from typing import Any, Iterable, Mapping, Sequence

from statman.definitions import (
    PASS_CODES,
    RESTART_CODES,
    event_code,
    event_end_xy,
    event_start_xy,
    event_time_sec,
    is_pass,
    is_restart,
    normalize_code,
)

DEFAULT_CLIP_OVERLAP_SECONDS = 5.0
MIN_OVERLAP_WINDOW_SECONDS = 5.0
SAME_CLIP_WINDOW_SECONDS = 1.5
SAME_CLIP_COORD_DISTANCE = 5.0
COORD_MATCH_DISTANCE = 15.0
LOOP_COORD_DISTANCE = 2.5
LOOP_LOOKBACK = 6
RESTART_DUP_TIME_SECONDS = 0.05
RESTART_DUP_DISTANCE = 5.0

REMOVAL_REASONS = (
    "overlap",
    "same-clip",
    "loop",
    "stoppage",
    "restart-duplicate",
    "replay",
)

PASS_FAMILY_CODES = frozenset(PASS_CODES) | {
    "PASS",
    "GK PASS",
    "GK_PASS",
    "GKPASS",
}

STOPPAGE_START_CODES = frozenset(
    {
        "FOUL",
        "OFFSIDE",
        "CARD",
        "YELLOW",
        "YELLOW CARD",
        "YELLOW_CARD",
        "RED",
        "RED CARD",
        "RED_CARD",
        "SUB",
        "SUBSTITUTION",
        "GOAL",
        "OUT",
        "OUT OF PLAY",
        "OUT_OF_PLAY",
        "BALL OUT",
        "BALL_OUT",
        "STOPPAGE",
    }
)

RESTART_FILTER_CODES = frozenset(RESTART_CODES) | {
    "FK",
    "THROW",
    "CORNER",
    "GOALKICK",
    "KICKOFF",
    "PEN",
}

REPLAY_START_CODES = frozenset(
    {
        "REPLAY",
        "REPLAY START",
        "REPLAY_START",
        "REPLAYSTART",
    }
)
REPLAY_END_CODES = frozenset(
    {
        "REPLAY END",
        "REPLAY_END",
        "REPLAYEND",
        "END REPLAY",
        "END_REPLAY",
        "LIVE",
        "RESUME",
    }
)

NON_RESETTING_LIVE_CODES = frozenset({"RECOVERY", "DUEL", "AERIAL", "AERIAL DUEL", "AERIAL_DUEL"})


def clip_overlap_seconds(value: float | None = None) -> float:
    """Clip overlap used as the dedupe window. Never shorter than 5.0 s."""
    if value is None:
        raw = os.environ.get("STATMAN_CLIP_OVERLAP", "").strip()
        try:
            value = float(raw) if raw else DEFAULT_CLIP_OVERLAP_SECONDS
        except ValueError:
            value = DEFAULT_CLIP_OVERLAP_SECONDS
    try:
        overlap = float(value)
    except (TypeError, ValueError):
        overlap = DEFAULT_CLIP_OVERLAP_SECONDS
    if not math.isfinite(overlap) or overlap < 0:
        overlap = DEFAULT_CLIP_OVERLAP_SECONDS
    return max(overlap, MIN_OVERLAP_WINDOW_SECONDS)


def empty_report() -> dict[str, Any]:
    report = {reason: 0 for reason in REMOVAL_REASONS}
    report["removed_total"] = 0
    report["kept"] = 0
    report["input"] = 0
    return report


def _copy_event(event: Mapping[str, Any]) -> dict[str, Any]:
    copied = dict(event)
    attrs = copied.get("attributes")
    if isinstance(attrs, dict):
        copied["attributes"] = dict(attrs)
    clip_ids = copied.get("clip_ids")
    if isinstance(clip_ids, list):
        copied["clip_ids"] = list(clip_ids)
    return copied


def _codes_of(event: Mapping[str, Any]) -> set[str]:
    codes: set[str] = set()
    primary = event_code(event)
    if primary:
        codes.add(primary)
        codes.add(primary.replace(" ", "_"))
        codes.add(primary.replace(" ", ""))
    for key in ("code", "event_code", "label", "type", "type_name"):
        value = event.get(key)
        if value is None or value == "":
            continue
        if isinstance(value, dict):
            value = value.get("name")
        text = normalize_code(value)
        if text:
            codes.add(text)
            codes.add(text.replace(" ", "_"))
            codes.add(text.replace(" ", ""))
    return codes


def _team_of(event: Mapping[str, Any]) -> str:
    for key in ("team", "team_name", "side"):
        if event.get(key) is not None and str(event.get(key)) != "":
            return str(event[key])
    if event.get("team_id") is not None:
        return str(event["team_id"])
    return ""


def _shirt_of(event: Mapping[str, Any]) -> Any:
    for key in ("shirt", "shirt_number", "player_number", "jersey"):
        value = event.get(key)
        if value is None or value == "":
            continue
        return value
    return None


def _clip_ids_of(event: Mapping[str, Any]) -> set[Any]:
    ids: set[Any] = set()
    raw = event.get("clip_ids")
    if isinstance(raw, (list, tuple, set)):
        ids.update(raw)
    elif raw is not None and raw != "":
        ids.add(raw)
    for key in ("clip_id", "clip", "clip_index"):
        value = event.get(key)
        if value is not None and value != "":
            ids.add(value)
    return ids


def _time_of(event: Mapping[str, Any]) -> float | None:
    return event_time_sec(event)


def _xy_of(event: Mapping[str, Any]) -> tuple[float | None, float | None]:
    return event_start_xy(event)


def _end_xy_of(event: Mapping[str, Any]) -> tuple[float | None, float | None]:
    return event_end_xy(event)


def _distance(
    a: tuple[float | None, float | None],
    b: tuple[float | None, float | None],
) -> float | None:
    if None in a or None in b:
        return None
    return math.hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))


def _coords_close(
    a: tuple[float | None, float | None],
    b: tuple[float | None, float | None],
    limit: float,
) -> bool:
    dist = _distance(a, b)
    if dist is None:
        return True
    return dist <= limit


def _is_pass_event(event: Mapping[str, Any]) -> bool:
    codes = _codes_of(event)
    if any(is_pass(code) or code in PASS_FAMILY_CODES for code in codes):
        return True
    type_name = normalize_code(event.get("type"))
    return type_name in {"PASS", "GK PASS", "GK_PASS"}


def _is_restart_event(event: Mapping[str, Any]) -> bool:
    codes = _codes_of(event)
    if any(is_restart(code) or code in RESTART_FILTER_CODES for code in codes):
        return True
    type_name = normalize_code(event.get("type"))
    return type_name in {"FREE KICK", "FREE_KICK", "THROW IN", "THROW_IN", "CORNER", "GOAL KICK", "GOAL_KICK", "KICK OFF", "KICK_OFF", "PENALTY"}


def _is_stoppage_start(event: Mapping[str, Any]) -> bool:
    codes = _codes_of(event)
    if codes & STOPPAGE_START_CODES:
        return True
    detail = normalize_code(event.get("detail"))
    # Only treat detail as a stoppage marker when the event itself is a stoppage-like tag.
    if codes & {"OUT", "STOPPAGE", "GAP"} and ("OUT OF PLAY" in detail or detail in STOPPAGE_START_CODES):
        return True
    type_name = normalize_code(event.get("type"))
    return type_name in {"FOUL", "CARD", "GOAL", "OFFSIDE"}


def _is_replay_start(event: Mapping[str, Any]) -> bool:
    codes = _codes_of(event)
    if codes & REPLAY_START_CODES:
        return True
    if event.get("replay") is True and not _is_replay_end(event):
        return True
    attrs = event.get("attributes") if isinstance(event.get("attributes"), dict) else {}
    if attrs.get("replay") is True and not _is_replay_end(event):
        return True
    detail = normalize_code(event.get("detail"))
    return detail in REPLAY_START_CODES


def _is_replay_end(event: Mapping[str, Any]) -> bool:
    codes = _codes_of(event)
    if codes & REPLAY_END_CODES:
        return True
    detail = normalize_code(event.get("detail"))
    return detail in REPLAY_END_CODES


def _action_family(event: Mapping[str, Any]) -> str:
    if _is_restart_event(event):
        return "restart"
    if _is_pass_event(event):
        return "pass"
    codes = _codes_of(event)
    if codes:
        return sorted(codes)[0]
    return normalize_code(event.get("type")) or "event"


def _shirts_compatible(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    shirt_a = _shirt_of(a)
    shirt_b = _shirt_of(b)
    if shirt_a is None or shirt_b is None:
        return True
    return str(shirt_a) == str(shirt_b)


def _different_clips(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    ids_a = _clip_ids_of(a)
    ids_b = _clip_ids_of(b)
    if not ids_a or not ids_b:
        return False
    return ids_a.isdisjoint(ids_b)


def _same_clip(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    ids_a = _clip_ids_of(a)
    ids_b = _clip_ids_of(b)
    if not ids_a and not ids_b:
        return True
    if not ids_a or not ids_b:
        return False
    return not ids_a.isdisjoint(ids_b)


def _compatible_overlap(a: Mapping[str, Any], b: Mapping[str, Any], window: float) -> bool:
    if _team_of(a) != _team_of(b):
        return False
    if _action_family(a) != _action_family(b):
        return False
    t_a = _time_of(a)
    t_b = _time_of(b)
    if t_a is None or t_b is None:
        return False
    if abs(t_a - t_b) > window:
        return False
    if not _shirts_compatible(a, b):
        return False
    return _coords_close(_xy_of(a), _xy_of(b), COORD_MATCH_DISTANCE)


def _compatible_same_clip(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    if _team_of(a) != _team_of(b):
        return False
    if _action_family(a) != _action_family(b):
        return False
    t_a = _time_of(a)
    t_b = _time_of(b)
    if t_a is None or t_b is None:
        return False
    if abs(t_a - t_b) > SAME_CLIP_WINDOW_SECONDS:
        return False
    if not _shirts_compatible(a, b):
        return False
    start_a, start_b = _xy_of(a), _xy_of(b)
    end_a, end_b = _end_xy_of(a), _end_xy_of(b)
    start_dist = _distance(start_a, start_b)
    end_dist = _distance(end_a, end_b)
    if start_dist is None:
        # Missing coordinates: only collapse near-identical timestamps.
        return abs((_time_of(a) or 0.0) - (_time_of(b) or 0.0)) <= 0.6
    if start_dist > SAME_CLIP_COORD_DISTANCE:
        return False
    if end_dist is None:
        return start_dist <= 2.0
    return end_dist <= SAME_CLIP_COORD_DISTANCE


def _richness(event: Mapping[str, Any]) -> tuple[int, float, int]:
    filled = 0
    for key in ("shirt", "player", "x", "y", "x1", "y1", "x2", "y2", "outcome", "code", "detail"):
        if event.get(key) not in (None, ""):
            filled += 1
    confidence = event.get("confidence")
    try:
        conf = float(confidence) if confidence is not None else 0.0
    except (TypeError, ValueError):
        conf = 0.0
    clip_count = len(_clip_ids_of(event))
    return filled, conf, clip_count


def _merge_kept(keep: dict[str, Any], other: Mapping[str, Any]) -> dict[str, Any]:
    merged = dict(keep)
    for key, value in other.items():
        if key in {"attributes", "clip_ids", "issues"}:
            continue
        if merged.get(key) in (None, "") and value not in (None, ""):
            merged[key] = value
    attrs = dict(merged.get("attributes") or {})
    other_attrs = other.get("attributes") if isinstance(other.get("attributes"), dict) else {}
    for key, value in other_attrs.items():
        attrs.setdefault(key, value)
    if attrs:
        merged["attributes"] = attrs
    clip_ids = sorted(_clip_ids_of(merged) | _clip_ids_of(other), key=lambda v: str(v))
    if clip_ids:
        merged["clip_ids"] = clip_ids
    return merged


def _prefer(a: dict[str, Any], b: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    if _richness(a) >= _richness(b):
        return a, b
    return b, a


def _bump(report: dict[str, Any], reason: str, count: int = 1) -> None:
    report[reason] = int(report.get(reason, 0)) + count
    report["removed_total"] = int(report.get("removed_total", 0)) + count


def _filter_replay(events: list[dict[str, Any]], report: dict[str, Any]) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    in_replay = False
    replay_until: float | None = None
    for event in events:
        t = _time_of(event)
        if _is_replay_end(event):
            in_replay = False
            replay_until = None
            _bump(report, "replay")
            continue
        if _is_replay_start(event):
            in_replay = True
            duration = None
            attrs = event.get("attributes") if isinstance(event.get("attributes"), dict) else {}
            for key in ("duration", "duration_sec", "replay_duration"):
                raw = event.get(key, attrs.get(key))
                if raw is None or raw == "":
                    continue
                try:
                    duration = float(raw)
                    break
                except (TypeError, ValueError):
                    continue
            if duration is not None and t is not None:
                replay_until = t + duration
            _bump(report, "replay")
            continue
        if in_replay:
            if replay_until is not None and t is not None and t > replay_until:
                in_replay = False
                replay_until = None
            else:
                _bump(report, "replay")
                continue
        kept.append(event)
    return kept


def _dedupe_overlap(
    events: list[dict[str, Any]],
    report: dict[str, Any],
    window: float,
) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    for event in events:
        match_index = None
        t_event = _time_of(event)
        for index in range(len(kept) - 1, -1, -1):
            candidate = kept[index]
            t_cand = _time_of(candidate)
            if t_event is not None and t_cand is not None and t_event - t_cand > window:
                break
            if not _different_clips(candidate, event):
                continue
            if _compatible_overlap(candidate, event, window):
                match_index = index
                break
        if match_index is None:
            kept.append(event)
            continue
        winner, loser = _prefer(event, kept[match_index])
        kept[match_index] = _merge_kept(winner, loser)
        _bump(report, "overlap")
    return kept


def _dedupe_same_clip(events: list[dict[str, Any]], report: dict[str, Any]) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    for event in events:
        duplicate = False
        t_event = _time_of(event)
        for candidate in reversed(kept):
            t_cand = _time_of(candidate)
            if t_event is not None and t_cand is not None and t_event - t_cand > SAME_CLIP_WINDOW_SECONDS:
                break
            if not _same_clip(candidate, event):
                continue
            if _compatible_same_clip(candidate, event):
                duplicate = True
                break
        if duplicate:
            _bump(report, "same-clip")
            continue
        kept.append(event)
    return kept


def _pass_signature(event: Mapping[str, Any]) -> tuple[tuple[float | None, float | None], tuple[float | None, float | None]]:
    return _xy_of(event), _end_xy_of(event)


def _is_loop_repeat(
    event: Mapping[str, Any],
    history: Sequence[Mapping[str, Any]],
) -> bool:
    start, end = _pass_signature(event)
    if start[0] is None or start[1] is None or end[0] is None or end[1] is None:
        return False
    recent = list(history)[-LOOP_LOOKBACK:]
    if not recent:
        return False
    for prev in recent:
        prev_start, prev_end = _pass_signature(prev)
        if prev_end[0] is None or prev_end[1] is None:
            continue
        same_start = _distance(start, prev_start) is not None and _distance(start, prev_start) <= LOOP_COORD_DISTANCE
        same_end = _distance(end, prev_end) is not None and _distance(end, prev_end) <= LOOP_COORD_DISTANCE
        if same_start and same_end:
            return True
    # Repeating coordinate cycle: the last two kept passes reappear in order.
    if len(recent) >= 2:
        first_start, first_end = _pass_signature(recent[-2])
        second_start, second_end = _pass_signature(recent[-1])
        cycle_back = (
            _distance(start, first_start) is not None
            and _distance(start, first_start) <= LOOP_COORD_DISTANCE
            and (
                end[0] is None
                or first_end[0] is None
                or (
                    _distance(end, first_end) is not None
                    and _distance(end, first_end) <= LOOP_COORD_DISTANCE
                )
            )
        )
        returned_from_pair = (
            _distance(second_start, first_end) is not None
            and _distance(second_start, first_end) <= LOOP_COORD_DISTANCE
        ) or (
            _distance(second_end, first_start) is not None
            and _distance(second_end, first_start) <= LOOP_COORD_DISTANCE
        )
        if cycle_back and returned_from_pair:
            return True
    return False


def _drop_coordinate_loops(events: list[dict[str, Any]], report: dict[str, Any]) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    history_by_team: dict[str, list[dict[str, Any]]] = {}
    for event in events:
        if not _is_pass_event(event) or _is_restart_event(event):
            kept.append(event)
            continue
        team = _team_of(event)
        history = history_by_team.setdefault(team, [])
        if _is_loop_repeat(event, history):
            _bump(report, "loop")
            continue
        kept.append(event)
        history.append(event)
    return kept


def _drop_restart_duplicates(events: list[dict[str, Any]], report: dict[str, Any]) -> list[dict[str, Any]]:
    drop_indexes: set[int] = set()
    for index, event in enumerate(events):
        if not _is_restart_event(event):
            continue
        t_restart = _time_of(event)
        xy_restart = _xy_of(event)
        team = _team_of(event)
        for neighbor in (index - 1, index + 1):
            if neighbor < 0 or neighbor >= len(events) or neighbor in drop_indexes:
                continue
            other = events[neighbor]
            if not _is_pass_event(other) or _is_restart_event(other):
                continue
            if _team_of(other) and team and _team_of(other) != team:
                continue
            t_other = _time_of(other)
            if t_restart is None or t_other is None:
                continue
            if abs(t_restart - t_other) > RESTART_DUP_TIME_SECONDS:
                continue
            if not _coords_close(xy_restart, _xy_of(other), RESTART_DUP_DISTANCE):
                continue
            drop_indexes.add(neighbor)
    kept: list[dict[str, Any]] = []
    for index, event in enumerate(events):
        if index in drop_indexes:
            _bump(report, "restart-duplicate")
            continue
        kept.append(event)
    return kept


def _drop_stoppage_passes(events: list[dict[str, Any]], report: dict[str, Any]) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    stopped = False
    for event in events:
        if _is_stoppage_start(event):
            stopped = True
            kept.append(event)
            continue
        if _is_restart_event(event):
            stopped = False
            kept.append(event)
            continue
        if stopped and _is_pass_event(event):
            _bump(report, "stoppage")
            continue
        # RECOVERY, DUEL, and other live-looking tags do not reopen play.
        kept.append(event)
    return kept


def clean_events(
    events: Iterable[Mapping[str, Any]] | None,
    *,
    clip_overlap_seconds: float | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Return cleaned events and a removal-reason report.

    ``clip_overlap_seconds`` sets the overlap match window. The window is at
    least 5.0 seconds and defaults to the configured clip overlap.
    """
    report = empty_report()
    rows = [_copy_event(event) for event in (events or [])]
    report["input"] = len(rows)
    rows.sort(key=lambda event: (_time_of(event) is None, _time_of(event) or 0.0))

    window = clip_overlap_seconds_resolved(clip_overlap_seconds)
    rows = _filter_replay(rows, report)
    rows = _dedupe_overlap(rows, report, window)
    rows = _dedupe_same_clip(rows, report)
    rows = _drop_coordinate_loops(rows, report)
    rows = _drop_restart_duplicates(rows, report)
    rows = _drop_stoppage_passes(rows, report)

    report["kept"] = len(rows)
    return rows, report


def clip_overlap_seconds_resolved(value: float | None = None) -> float:
    return clip_overlap_seconds(value)
