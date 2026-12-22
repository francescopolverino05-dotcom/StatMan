"""Once Sport Analyser XML export from cleaned StatMan events.

Events are always passed through ``statman.dedupe.clean_events`` before any
XML is written. Progressive-pass and xG remarks use ``statman.definitions``.
The original ``video_path`` is referenced; video files are never copied.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence
from xml.etree.ElementTree import Element, SubElement, indent, tostring

from statman.dedupe import clean_events
from statman.definitions import (
    detail_words,
    event_code,
    event_end_xy,
    event_start_xy,
    event_time_sec,
    is_pass,
    is_progressive_pass,
    is_restart,
    is_shot,
    normalize_code,
    pass_completed,
    shot_is_on_target,
    shot_xg,
)

CARD_FOUL_WINDOW_SEC = 60.0
GOAL_SHOT_WINDOW_SEC = 5.0
DUEL_PAIR_WINDOW_SEC = 2.0
MIN_CLIP_SEC = 0.1

# Once Sport panel conventions. Home and away share the same buttons.
PANEL_BUTTONS: dict[str, tuple[str, str]] = {
    "PASS": ("Passaggi", "Attacking"),
    "GK_PASS": ("Passaggi", "Attacking"),
    "GK PASS": ("Passaggi", "Attacking"),
    "THROUGH": ("Passaggi filtranti", "Attacking"),
    "LONG": ("Lanci lunghi", "Attacking"),
    "HIGH PASS": ("Lanci lunghi", "Attacking"),
    "HIGH_PASS": ("Lanci lunghi", "Attacking"),
    "CROSS": ("Cross", "Attacking"),
    "CUTBACK": ("Cross", "Attacking"),
    "SHOT": ("Tiri", "Attacking"),
    "GOAL": ("Tiri", "Attacking"),
    "SHOT_PENALTY": ("Tiri", "Attacking"),
    "SHOT_FREEKICK": ("Tiri", "Attacking"),
    "DRIBBLE": ("1 contro 1 e dribbling", "Attacking"),
    "TAKE_ON": ("1 contro 1 e dribbling", "Attacking"),
    "TAKEON": ("1 contro 1 e dribbling", "Attacking"),
    "CARRY": ("Accelerazioni", "Attacking"),
    "DRIVE": ("Accelerazioni", "Attacking"),
    "INTERCEPT": ("Palle intercettate", "Defending"),
    "INTERCEPTION": ("Palle intercettate", "Defending"),
    "RECOVERY": ("Recupero", "Defending"),
    "CLEAR": ("Spazzate", "Defending"),
    "CLEARANCE": ("Spazzate", "Defending"),
    "TACKLE": ("Duelli difensivi", "Defending"),
    "PLAYER SUCCESSFUL TACKLE": ("Duelli difensivi", "Defending"),
    "SAVE": ("Parate portiere", "Defending"),
    "GK_SAVE": ("Parate portiere", "Defending"),
    "GK SAVE": ("Parate portiere", "Defending"),
    "BLOCK": ("1 contro 1 Difesa", "Defending"),
    "BALL PLAYER BLOCK": ("1 contro 1 Difesa", "Defending"),
    "AERIAL": ("Duelli aerei", "Defending"),
    "AERIAL DUEL": ("Duelli aerei", "Defending"),
    "AERIAL_DUEL": ("Duelli aerei", "Defending"),
    "DUEL": ("Duelli difensivi", "Defending"),
    "GROUND_DUEL": ("Duelli difensivi", "Defending"),
    "GROUND DUEL": ("Duelli difensivi", "Defending"),
    "CORNER": ("Calcio d'angolo", "Other"),
    "FK": ("Calcio di punizione", "Other"),
    "FREE_KICK": ("Calcio di punizione", "Other"),
    "FREE KICK": ("Calcio di punizione", "Other"),
    "PEN": ("Calcio di punizione", "Other"),
    "PENALTY": ("Calcio di punizione", "Other"),
    "THROW": ("Rimesse laterali", "Other"),
    "THROW_IN": ("Rimesse laterali", "Other"),
    "THROW IN": ("Rimesse laterali", "Other"),
    "GOALKICK": ("Goal_kick", "Other"),
    "GOAL_KICK": ("Goal_kick", "Other"),
    "GOAL KICK": ("Goal_kick", "Other"),
    "KICKOFF": ("Inizio tempo", "Other"),
    "KICK_OFF": ("Inizio tempo", "Other"),
    "KICK OFF": ("Inizio tempo", "Other"),
    "OFFSIDE": ("Fuori gioco", "Other"),
    "FOUL": ("Falli", "Other"),
    "CARD": ("Cartellino", "Other"),
    "YELLOW": ("Cartellino", "Other"),
    "YELLOW CARD": ("Cartellino", "Other"),
    "YELLOW_CARD": ("Cartellino", "Other"),
    "RED": ("Cartellino", "Other"),
    "RED CARD": ("Cartellino", "Other"),
    "RED_CARD": ("Cartellino", "Other"),
    "BALL_LOST": ("Palle perse", "Other"),
    "BALL LOST": ("Palle perse", "Other"),
    "TURNOVER": ("Palle perse", "Other"),
}

SHOT_PAD = (6.0, 8.0)
CORNER_PAD = (4.0, 8.0)
SET_PIECE_PAD = (4.0, 6.0)
DEFAULT_PAD = (3.0, 3.0)

SET_PIECE_CODES = frozenset(
    {
        "CORNER",
        "FK",
        "FREE_KICK",
        "FREE KICK",
        "PEN",
        "PENALTY",
        "THROW",
        "THROW_IN",
        "THROW IN",
        "GOALKICK",
        "GOAL_KICK",
        "GOAL KICK",
        "KICKOFF",
        "KICK_OFF",
        "KICK OFF",
        "OFFSIDE",
    }
)

CARD_CODES = frozenset(
    {
        "CARD",
        "YELLOW",
        "YELLOW CARD",
        "YELLOW_CARD",
        "RED",
        "RED CARD",
        "RED_CARD",
    }
)

DUEL_CODES = frozenset(
    {
        "DUEL",
        "AERIAL",
        "AERIAL DUEL",
        "AERIAL_DUEL",
        "GROUND_DUEL",
        "GROUND DUEL",
    }
)

SKIP_CODES = frozenset(
    {
        "REPLAY",
        "REPLAY START",
        "REPLAY_START",
        "REPLAY END",
        "REPLAY_END",
        "OUT",
        "STOPPAGE",
        "HALF END",
        "HALF_END",
        "HALF START",
        "HALF_START",
    }
)


def _team_of(event: Mapping[str, Any]) -> str:
    for key in ("team", "team_name", "side"):
        value = event.get(key)
        if value is not None and str(value) not in {"", "nan", "None"}:
            return str(value)
    if event.get("team_id") is not None:
        return str(event["team_id"])
    return ""


def _shirt_of(event: Mapping[str, Any]) -> str:
    for key in ("shirt", "shirt_number", "player_number", "jersey"):
        value = event.get(key)
        if value is None or value == "":
            continue
        return str(value)
    return ""


def _player_of(event: Mapping[str, Any]) -> str:
    for key in ("player", "player_name", "name"):
        value = event.get(key)
        if value is None or value == "":
            continue
        if isinstance(value, dict):
            name = value.get("name")
            if name:
                return str(name)
            continue
        return str(value)
    return ""


def _side_of(event: Mapping[str, Any], home_team: str, away_team: str) -> str:
    team = _team_of(event).strip()
    lowered = team.lower()
    if lowered in {"home", home_team.strip().lower()}:
        return "home"
    if lowered in {"away", away_team.strip().lower()}:
        return "away"
    return ""


def _pitch_of(events: Sequence[Mapping[str, Any]], pitch: str | None) -> str:
    if pitch:
        return pitch
    for event in events:
        named = event.get("pitch")
        if named:
            return str(named)
        x, _ = event_start_xy(event)
        if x is not None and x > 105.0:
            return "statsbomb" if x <= 120.0 else "percent"
    return "percent"


def _codes_of(event: Mapping[str, Any]) -> set[str]:
    codes: set[str] = set()
    primary = event_code(event)
    if primary:
        codes.add(primary)
        codes.add(primary.replace(" ", "_"))
        codes.add(primary.replace("_", " "))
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
            codes.add(text.replace("_", " "))
    return codes


def _is_card(event: Mapping[str, Any]) -> bool:
    codes = _codes_of(event)
    if codes & CARD_CODES:
        return True
    type_name = normalize_code(event.get("type"))
    return type_name in {"CARD", "YELLOW CARD", "RED CARD"}


def _is_foul(event: Mapping[str, Any]) -> bool:
    return "FOUL" in _codes_of(event) or normalize_code(event.get("type")) == "FOUL"


def _is_duel(event: Mapping[str, Any]) -> bool:
    return bool(_codes_of(event) & DUEL_CODES)


def _is_goal_tag(event: Mapping[str, Any]) -> bool:
    codes = _codes_of(event)
    if "GOAL" in codes and "SHOT" not in codes:
        words = detail_words(event.get("detail")) | detail_words(event.get("outcome"))
        return "GOAL" in codes or "GOAL" in words
    return False


def _card_label(event: Mapping[str, Any]) -> str:
    words = (
        detail_words(event.get("detail"))
        | detail_words(event.get("outcome"))
        | detail_words(event.get("code"))
        | _codes_of(event)
    )
    if "RED" in words:
        return "red card"
    if "YELLOW" in words:
        return "yellow card"
    return "card"


def _lookup_button(event: Mapping[str, Any]) -> tuple[str, str] | None:
    codes = _codes_of(event)
    if codes & SKIP_CODES:
        return None
    if _is_card(event):
        return PANEL_BUTTONS["CARD"]
    for code in codes:
        mapped = PANEL_BUTTONS.get(code) or PANEL_BUTTONS.get(code.replace("_", " "))
        if mapped:
            button, panel = mapped
            if code in DUEL_CODES or code.replace("_", " ") in DUEL_CODES:
                button, panel = _duel_button(event)
            return button, panel
    if is_pass(event_code(event)):
        return PANEL_BUTTONS["PASS"]
    if is_shot(event_code(event)):
        return PANEL_BUTTONS["SHOT"]
    if is_restart(event_code(event)):
        return ("Calcio di punizione", "Other")
    return None


def _duel_button(event: Mapping[str, Any]) -> tuple[str, str]:
    codes = _codes_of(event)
    if codes & {"AERIAL", "AERIAL DUEL", "AERIAL_DUEL"}:
        return "Duelli aerei", "Defending"
    x, _ = event_start_xy(event)
    # Attacking-half contests use the offensive duel button.
    if x is not None and float(x) >= 50.0:
        return "Duelli offensivi", "Attacking"
    return "Duelli difensivi", "Defending"


def _outcome_flags(event: Mapping[str, Any]) -> tuple[bool, bool]:
    """Return (isGood, isBad) using Once Sport stat conventions."""
    code = event_code(event)
    words = (
        detail_words(event.get("detail"))
        | detail_words(event.get("outcome"))
        | detail_words(event.get("result"))
        | detail_words(code)
    )
    attrs = event.get("attributes") if isinstance(event.get("attributes"), dict) else {}
    outcome = event.get("outcome") or attrs.get("outcome") or event.get("result")

    if is_shot(code) or _is_goal_tag(event) or "GOAL" in words:
        on_target = shot_is_on_target(
            detail=event.get("detail"),
            outcome=outcome,
            on_target=event.get("on_target", attrs.get("on_target")),
            code=code,
        )
        if on_target or "GOAL" in words or normalize_code(code) == "GOAL":
            return True, False
        if words & {"OFF", "BLOCKED", "FAIL", "OFFTARGET"} or "OFF TARGET" in normalize_code(
            event.get("detail")
        ):
            return False, True
        outcome_text = str(outcome or "").strip().lower()
        if outcome_text in {"off", "off target", "blocked", "fail", "wayward", "post"}:
            return False, True
        return False, False

    if is_pass(code) or is_restart(code):
        if pass_completed(event) or "OK" in words:
            if "FAIL" in words:
                return False, True
            return True, False
        if words & {"FAIL", "INCOMPLETE"} or str(outcome or "").strip().lower() in {
            "fail",
            "failed",
            "incomplete",
        }:
            return False, True
        return False, False

    if _is_duel(event) or "TACKLE" in _codes_of(event):
        if words & {"WON", "WIN", "OK", "SUCCESS"} or str(outcome or "").strip().lower() in {
            "won",
            "win",
            "ok",
            "success",
        }:
            return True, False
        if words & {"LOST", "FAIL", "LOSS"} or str(outcome or "").strip().lower() in {
            "lost",
            "fail",
            "loss",
        }:
            return False, True
        return False, False

    if "OK" in words or str(outcome or "").strip().lower() in {"ok", "success", "won", "complete"}:
        return True, False
    if "FAIL" in words or str(outcome or "").strip().lower() in {"fail", "failed", "lost"}:
        return False, True
    return False, False


def _shot_flags(event: Mapping[str, Any]) -> tuple[bool, bool]:
    words = detail_words(event.get("detail"))
    penalty = "PEN" in words or "PENALTY" in words or event_code(event) in {"PEN", "PENALTY"}
    header = "HEAD" in words or "HEADER" in words
    attrs = event.get("attributes") if isinstance(event.get("attributes"), dict) else {}
    if attrs.get("penalty"):
        penalty = True
    if attrs.get("header") or str(attrs.get("body_part") or "").lower() == "head":
        header = True
    return penalty, header


def _provided_xg(event: Mapping[str, Any]) -> Any:
    if event.get("xg") is not None:
        return event.get("xg")
    attrs = event.get("attributes") if isinstance(event.get("attributes"), dict) else {}
    if attrs.get("xg") is not None:
        return attrs.get("xg")
    detail = str(event.get("detail") or "")
    upper = detail.upper()
    if "XG" in upper:
        tail = upper.split("XG", 1)[1]
        num = ""
        for ch in tail:
            if ch.isdigit() or ch in ".-":
                num += ch
            elif num:
                break
        if num:
            return num
    return None


def _remarks(
    event: Mapping[str, Any],
    *,
    pitch: str,
    extra: Sequence[str] = (),
) -> str:
    parts: list[str] = [part for part in extra if part]
    code = event_code(event)
    if is_pass(code) or code in {"PASS", "CROSS", "THROUGH", "LONG", "CUTBACK", "GK_PASS"}:
        sx, sy = event_start_xy(event)
        ex, ey = event_end_xy(event)
        if is_progressive_pass(sx, sy, ex, ey, code=code, pitch=pitch):
            parts.append("progressive")
    if is_shot(code) or _is_goal_tag(event):
        sx, sy = event_start_xy(event)
        penalty, header = _shot_flags(event)
        value = shot_xg(
            _provided_xg(event),
            x=sx,
            y=sy,
            pitch=pitch,
            penalty=penalty,
            header=header,
        )
        parts.append(f"xG {value:.3f}")
        words = detail_words(event.get("detail")) | detail_words(event.get("outcome")) | detail_words(code)
        if "GOAL" in words or normalize_code(code) == "GOAL":
            parts.append("GOAL")
    if _is_card(event):
        parts.append(_card_label(event))
    # Keep insertion order and drop duplicates.
    seen: set[str] = set()
    ordered: list[str] = []
    for part in parts:
        if part in seen:
            continue
        seen.add(part)
        ordered.append(part)
    return "; ".join(ordered)


def _pad_for(event: Mapping[str, Any]) -> tuple[float, float]:
    codes = _codes_of(event)
    if is_shot(event_code(event)) or codes & {"SHOT", "GOAL"}:
        return SHOT_PAD
    if "CORNER" in codes:
        return CORNER_PAD
    if codes & SET_PIECE_CODES or is_restart(event_code(event)):
        return SET_PIECE_PAD
    return DEFAULT_PAD


def clip_window(event: Mapping[str, Any]) -> tuple[float, float]:
    """Return padded ``(start, end)`` with start >= 0 and end > start."""
    when = event_time_sec(event)
    if when is None:
        when = 0.0
    pre, post = _pad_for(event)
    start = max(0.0, float(when) - pre)
    end = float(when) + post
    raw_end = event.get("end_time_sec", event.get("end_sec"))
    if raw_end is not None and raw_end != "":
        try:
            end = max(end, float(raw_end) + post)
        except (TypeError, ValueError):
            pass
    if end <= start:
        end = start + MIN_CLIP_SEC
    return start, end


def _format_time(seconds: float) -> str:
    value = max(0.0, float(seconds))
    whole = int(value)
    frac = value - whole
    hours, rem = divmod(whole, 3600)
    minutes, secs = divmod(rem, 60)
    if frac >= 0.0005:
        return f"{hours:02d}:{minutes:02d}:{secs + frac:06.3f}"
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def parse_xml_time(value: str | None) -> float:
    """Parse Once Sport ``HH:MM:SS`` or decimal-second timestamps."""
    text = str(value or "0").strip()
    if not text:
        return 0.0
    if ":" in text:
        parts = [float(part) for part in text.split(":")]
        while len(parts) < 3:
            parts.insert(0, 0.0)
        hours, minutes, seconds = parts[-3:]
        return hours * 3600.0 + minutes * 60.0 + seconds
    return float(text)


def _display_team(event: Mapping[str, Any], home_team: str, away_team: str) -> str:
    """Resolve stored ``home`` / ``away`` labels to the actual club names."""
    side = _side_of(event, home_team, away_team)
    if side == "home":
        return home_team
    if side == "away":
        return away_team
    return _team_of(event)


def _action_name(
    event: Mapping[str, Any],
    button: str,
    *,
    home_team: str = "Home",
    away_team: str = "Away",
) -> str:
    shirt = _shirt_of(event)
    player = _player_of(event)
    if shirt and player:
        actor = f"({shirt}) {player}"
    elif player:
        actor = player
    elif shirt:
        actor = f"({shirt})"
    else:
        actor = _display_team(event, home_team, away_team) or "Team"
    return f"{actor} / {button}"


def _field_mapper(event: Mapping[str, Any]) -> str:
    x, y = event_start_xy(event)
    if x is None or y is None:
        return "Football ;;fm;; 105 ;;fm;; 68 ;;fm;; []"
    return f'Football ;;fm;; 105 ;;fm;; 68 ;;fm;; [{{"x":{round(float(x), 1)},"y":{round(float(y), 1)}}}]'


def _merge_goal_tags(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fold a standalone GOAL into a nearby same-team shot."""
    used_goals: set[int] = set()
    shots_by_index: dict[int, dict[str, Any]] = {}
    for index, event in enumerate(events):
        if not is_shot(event_code(event)) or _is_goal_tag(event):
            continue
        shots_by_index[index] = event
    for goal_index, goal in enumerate(events):
        if not _is_goal_tag(goal):
            continue
        goal_t = event_time_sec(goal)
        goal_team = _team_of(goal)
        match_index = None
        for shot_index, shot in shots_by_index.items():
            shot_t = event_time_sec(shot)
            if goal_t is None or shot_t is None:
                continue
            if abs(goal_t - shot_t) > GOAL_SHOT_WINDOW_SEC:
                continue
            if goal_team and _team_of(shot) and goal_team != _team_of(shot):
                continue
            match_index = shot_index
            break
        if match_index is None:
            continue
        shot = dict(shots_by_index[match_index])
        detail = str(shot.get("detail") or "")
        if "GOAL" not in detail.upper():
            shot["detail"] = (detail + " GOAL").strip()
        shot["outcome"] = shot.get("outcome") or "GOAL"
        shot["on_target"] = True
        shots_by_index[match_index] = shot
        events[match_index] = shot
        used_goals.add(goal_index)
    return [event for index, event in enumerate(events) if index not in used_goals]


def _pair_logged_duels(events: Sequence[Mapping[str, Any]]) -> set[int]:
    """Indexes of opposite-side duel logs that describe the same contest.

    Each logged event is still exported once. The set is used so a later
    synthesis step cannot emit the contest again.
    """
    paired: set[int] = set()
    duel_indexes = [index for index, event in enumerate(events) if _is_duel(event)]
    for left_pos, left_index in enumerate(duel_indexes):
        if left_index in paired:
            continue
        left = events[left_index]
        left_t = event_time_sec(left)
        left_team = _team_of(left)
        for right_index in duel_indexes[left_pos + 1 :]:
            if right_index in paired:
                continue
            right = events[right_index]
            right_t = event_time_sec(right)
            if left_t is None or right_t is None:
                continue
            if abs(left_t - right_t) > DUEL_PAIR_WINDOW_SEC:
                continue
            right_team = _team_of(right)
            if left_team and right_team and left_team == right_team:
                continue
            paired.add(left_index)
            paired.add(right_index)
            break
    return paired


def _attach_cards(
    events: Sequence[Mapping[str, Any]],
) -> tuple[dict[int, list[str]], set[int]]:
    """Map foul index -> card remarks. Standalone cards stay as card events."""
    attached: dict[int, list[str]] = {}
    consumed_cards: set[int] = set()
    foul_indexes = [index for index, event in enumerate(events) if _is_foul(event)]
    for card_index, card in enumerate(events):
        if not _is_card(card):
            continue
        card_t = event_time_sec(card)
        card_team = _team_of(card)
        match_index = None
        best_dt = None
        for foul_index in foul_indexes:
            foul = events[foul_index]
            foul_t = event_time_sec(foul)
            if card_t is None or foul_t is None:
                continue
            dt = card_t - foul_t
            if dt < 0 or dt > CARD_FOUL_WINDOW_SEC:
                continue
            if card_team and _team_of(foul) and card_team != _team_of(foul):
                continue
            if best_dt is None or dt < best_dt:
                best_dt = dt
                match_index = foul_index
        if match_index is None:
            continue
        attached.setdefault(match_index, []).append(_card_label(card))
        consumed_cards.add(card_index)
    return attached, consumed_cards


def _build_analysis(
    events: Sequence[Mapping[str, Any]],
    *,
    video_path: str,
    analysed_team: str,
    opposition_team: str,
    title: str,
    analysis_id: str,
    pitch: str,
    side: str | None,
    home_team: str,
    away_team: str,
) -> str:
    attached_cards, consumed_cards = _attach_cards(events)
    _pair_logged_duels(events)

    root = Element(
        "analysis",
        {
            "dbVersion": "5.2.0",
            "id": analysis_id,
            "title": title,
            "type": "0",
            "creationDate": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
            "videoFilepath": video_path,
            "analysedTeam": analysed_team,
            "oppositionTeam": opposition_team,
        },
    )
    SubElement(root, "info")
    actions_el = SubElement(root, "actions")

    emitted_duel_keys: set[tuple[str, int]] = set()
    action_index = 0
    for index, event in enumerate(events):
        if index in consumed_cards:
            continue
        if side:
            event_side = _side_of(event, home_team, away_team)
            if event_side and event_side != side:
                continue
            if not event_side and _team_of(event) and _team_of(event) not in {analysed_team, side}:
                continue
        mapped = _lookup_button(event)
        if mapped is None:
            continue
        button, panel = mapped
        if _is_duel(event):
            when = event_time_sec(event) or 0.0
            # One emit per logged contest bucket. Opposite-side logs keep their
            # own team key so a paired contest is not written twice for one team.
            duel_key = (_team_of(event) or side or "team", int(round(when)))
            if duel_key in emitted_duel_keys:
                continue
            emitted_duel_keys.add(duel_key)
        start, end = clip_window(event)
        is_good, is_bad = _outcome_flags(event)
        extra = attached_cards.get(index, [])
        remark = _remarks(event, pitch=pitch, extra=extra)
        action_index += 1
        action = SubElement(
            actions_el,
            "action",
            {
                "id": str(event.get("id") or uuid.uuid4()),
                "actionName": _action_name(event, button, home_team=home_team, away_team=away_team),
                "actionType": panel,
                "isBad": "True" if is_bad else "False",
                "isFavorite": "False",
                "isGood": "True" if is_good else "False",
                "remark": remark,
                "videoFilepath": video_path,
                "startTime": _format_time(start),
                "endTime": _format_time(end),
                "fieldMapper": _field_mapper(event),
            },
        )
        SubElement(action, "players")
        SubElement(action, "drawingelements")

    SubElement(root, "playlists")
    indent(root, space="  ")
    xml = tostring(root, encoding="unicode")
    return '<?xml version="1.0" encoding="utf-8"?>\n' + xml + "\n"


def export_oncesport_xml(
    events: Iterable[Mapping[str, Any]] | None,
    *,
    video_path: str,
    home_team: str = "Home",
    away_team: str = "Away",
    side: str | None = None,
    pitch: str | None = None,
    match_id: str | None = None,
    title: str | None = None,
    clip_overlap_seconds: float | None = None,
) -> str:
    """Clean ``events`` and return one Once Sport ``<analysis>`` XML document.

    ``video_path`` is written into the XML as a reference. The video file is
    not copied or bundled. ``side`` may be ``home``, ``away``, or omitted to
    include both teams in one analysis.
    """
    if not video_path:
        raise ValueError("video_path is required")
    if side is not None and side not in {"home", "away"}:
        raise ValueError("side must be 'home', 'away', or omitted")

    cleaned, _report = clean_events(list(events or []), clip_overlap_seconds=clip_overlap_seconds)
    cleaned = _merge_goal_tags(cleaned)
    pitch_name = _pitch_of(cleaned, pitch)
    analysis_title = title or f"{home_team} v {away_team}"
    if side == "away":
        analysed, opposition = away_team, home_team
    elif side == "home":
        analysed, opposition = home_team, away_team
    else:
        analysed, opposition = home_team, away_team
    analysis_id = match_id or str(uuid.uuid4())
    if side:
        analysis_id = f"{analysis_id}-{side}"
    return _build_analysis(
        cleaned,
        video_path=str(video_path),
        analysed_team=analysed,
        opposition_team=opposition,
        title=analysis_title,
        analysis_id=analysis_id,
        pitch=pitch_name,
        side=side,
        home_team=home_team,
        away_team=away_team,
    )


def export_oncesport_pair(
    events: Iterable[Mapping[str, Any]] | None,
    *,
    video_path: str,
    home_team: str = "Home",
    away_team: str = "Away",
    pitch: str | None = None,
    match_id: str | None = None,
    title: str | None = None,
    clip_overlap_seconds: float | None = None,
) -> dict[str, str]:
    """Return ``{"home": xml, "away": xml}`` Once Sport analyses."""
    kwargs = dict(
        video_path=video_path,
        home_team=home_team,
        away_team=away_team,
        pitch=pitch,
        match_id=match_id,
        title=title,
        clip_overlap_seconds=clip_overlap_seconds,
    )
    rows = list(events or [])
    return {
        "home": export_oncesport_xml(rows, side="home", **kwargs),
        "away": export_oncesport_xml(rows, side="away", **kwargs),
    }


def write_oncesport_xml(
    events: Iterable[Mapping[str, Any]] | None,
    destination: str | Path,
    *,
    video_path: str,
    home_team: str = "Home",
    away_team: str = "Away",
    side: str | None = None,
    pitch: str | None = None,
    match_id: str | None = None,
    title: str | None = None,
) -> Path:
    """Write Once Sport XML to ``destination``. Does not copy the video."""
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    xml = export_oncesport_xml(
        events,
        video_path=video_path,
        home_team=home_team,
        away_team=away_team,
        side=side,
        pitch=pitch,
        match_id=match_id,
        title=title,
    )
    path.write_text(xml, encoding="utf-8")
    return path
