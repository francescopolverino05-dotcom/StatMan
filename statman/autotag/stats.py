"""Team and player stats from autotag events.

Counts follow ``statman.definitions``. Events are cleaned by
``statman.dedupe`` before any totals are counted.
"""

from __future__ import annotations

from typing import Any, Mapping

from statman.dedupe import clean_events
from statman.definitions import (
    DEFINITION_TEXT,
    event_code,
    event_end_xy,
    event_start_xy,
    free_kick_inside_30m,
    is_pass,
    is_restart,
    is_shot,
    is_progressive_pass,
    pass_accuracy,
    pass_completed,
    possession_from_events,
    ppda_from_events,
    save_follows_opponent_shot,
    shot_is_on_target,
    shot_xg,
)


def _confirmed(event: Mapping[str, Any]) -> bool:
    """Published stats count confirmed, corrected, and auto-accepted events only."""
    if event.get("confirmed") is False:
        return False
    if event.get("confirmed") is True:
        return True
    status = str(
        event.get("review_status") or event.get("status") or event.get("qa") or ""
    ).strip().lower()
    return status in {"confirmed", "corrected", "auto", "ok", "accepted"}


def _team_of(event: Mapping[str, Any]) -> str:
    for key in ("team", "team_name", "side"):
        if event.get(key) is not None:
            return str(event[key])
    if event.get("team_id") is not None:
        return str(event["team_id"])
    return ""


def _norm_team(value: Any) -> str:
    return str(value or "").strip().lower()


def canonical_team(
    label: Any,
    *,
    home_team: str | None = None,
    away_team: str | None = None,
) -> str:
    """Map ``home``/``away`` and club names onto a stable side key when possible."""

    text = str(label or "").strip()
    lowered = _norm_team(text)
    if not lowered:
        return ""
    if lowered == "home" or (home_team and lowered == _norm_team(home_team)):
        return "home"
    if lowered == "away" or (away_team and lowered == _norm_team(away_team)):
        return "away"
    return text


def _event_matches_query(
    event: Mapping[str, Any],
    team: str,
    *,
    home_team: str | None = None,
    away_team: str | None = None,
) -> bool:
    event_team = _team_of(event)
    if not event_team:
        return False
    query = canonical_team(team, home_team=home_team, away_team=away_team)
    labelled = canonical_team(event_team, home_team=home_team, away_team=away_team)
    if query and labelled and _norm_team(query) == _norm_team(labelled):
        return True
    return _norm_team(event_team) == _norm_team(team)


def _with_canonical_teams(
    events: list[Mapping[str, Any]],
    *,
    home_team: str | None = None,
    away_team: str | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for event in events:
        item = dict(event)
        mapped = canonical_team(_team_of(event), home_team=home_team, away_team=away_team)
        if mapped:
            item["team"] = mapped
        rows.append(item)
    return rows


def _pitch_of(events: list[Mapping[str, Any]]) -> str:
    for event in events:
        pitch = event.get("pitch")
        if pitch:
            return str(pitch)
        x, _ = event_start_xy(event)
        if x is not None and x > 105.0:
            return "statsbomb" if x <= 120.0 else "percent"
    return "percent"


def _shot_flags(event: Mapping[str, Any]) -> tuple[bool, bool]:
    detail = str(event.get("detail") or "")
    words = detail.upper()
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
    marker = "XG"
    upper = detail.upper()
    if marker in upper:
        tail = upper.split(marker, 1)[1]
        num = ""
        for ch in tail:
            if ch.isdigit() or ch in ".-":
                num += ch
            elif num:
                break
        if num:
            return num
    return None


def team_stats(
    events: list[Mapping[str, Any]],
    team: str,
    *,
    confirmed_only: bool = True,
    review_mode: bool = False,
    pitch: str | None = None,
    home_team: str | None = None,
    away_team: str | None = None,
) -> dict[str, Any]:
    """Count one team's stats from autotag events using the shared definitions.

    Published stats use confirmed events only. Pass ``review_mode=True`` to
    include unconfirmed events while reviewing. ``home_team`` / ``away_team``
    map club names onto events stored as ``home`` / ``away`` (case-insensitive).
    """
    use_confirmed_only = confirmed_only and not review_mode
    cleaned, _clean_report = clean_events(list(events))
    rows = [e for e in cleaned if (not use_confirmed_only) or _confirmed(e)]
    pitch_name = pitch or _pitch_of(rows)
    team_rows = [
        e for e in rows if _event_matches_query(e, team, home_team=home_team, away_team=away_team)
    ]
    opp_rows = [
        e
        for e in rows
        if _team_of(e) and not _event_matches_query(e, team, home_team=home_team, away_team=away_team)
    ]
    query_key = canonical_team(team, home_team=home_team, away_team=away_team) or str(team)
    possession_rows = _with_canonical_teams(rows, home_team=home_team, away_team=away_team)

    passes = [e for e in team_rows if is_pass(event_code(e))]
    completed = sum(1 for e in passes if pass_completed(e))
    prog_attempted = 0
    prog_completed = 0
    for event in passes:
        sx, sy = event_start_xy(event)
        ex, ey = event_end_xy(event)
        if is_progressive_pass(sx, sy, ex, ey, code=event_code(event), pitch=pitch_name):
            prog_attempted += 1
            if pass_completed(event):
                prog_completed += 1

    shots = [e for e in team_rows if is_shot(event_code(e))]
    on_target = 0
    xg_total = 0.0
    for event in shots:
        detail = event.get("detail")
        attrs = event.get("attributes") if isinstance(event.get("attributes"), dict) else {}
        if shot_is_on_target(
            detail=detail,
            outcome=event.get("outcome") or attrs.get("outcome"),
            on_target=event.get("on_target", attrs.get("on_target")),
            code=event_code(event),
        ):
            on_target += 1
        sx, sy = event_start_xy(event)
        penalty, header = _shot_flags(event)
        xg_total += shot_xg(
            _provided_xg(event),
            x=sx,
            y=sy,
            pitch=pitch_name,
            penalty=penalty,
            header=header,
        )

    free_kicks = [e for e in team_rows if event_code(e) in {"FK", "FREE KICK", "FREE_KICK"}]
    # Goal kicks are sometimes tagged FK with GOAL KICK in the detail.
    free_kicks = [
        e
        for e in free_kicks
        if "GOAL KICK" not in str(e.get("detail") or "").upper()
    ]
    fk_30 = 0
    for event in free_kicks:
        sx, sy = event_start_xy(event)
        if free_kick_inside_30m(sx, sy, pitch=pitch_name):
            fk_30 += 1

    return {
        "definitions": dict(DEFINITION_TEXT),
        "passes": len(passes),
        "passes_attempted": len(passes),
        "passes_completed": completed,
        "pass_accuracy": pass_accuracy(completed, len(passes)),
        "possession_pct": possession_from_events(possession_rows, query_key),
        "progressive_passes": prog_completed,
        "progressive_passes_completed": prog_completed,
        "progressive_passes_attempted": prog_attempted,
        "shots": len(shots),
        "shots_on_target": on_target,
        "shot_accuracy": pass_accuracy(on_target, len(shots)),
        "xg": round(xg_total, 3),
        "saves": sum(1 for e in team_rows if save_follows_opponent_shot(e, rows)),
        "free_kicks": len(free_kicks),
        "free_kicks_30m": fk_30,
        "ppda": ppda_from_events(team_rows, opp_rows, pitch=pitch_name),
        "restarts_excluded_from_passes": sum(1 for e in team_rows if is_restart(event_code(e))),
    }
