"""Aggregate film tags from video spotting — not the StatMan match sheet."""

from __future__ import annotations

from collections import Counter
from typing import Any

from statman.definitions import (
    DEFINITION_TEXT,
    event_code,
    is_pass,
    is_restart,
    is_shot,
    possession_from_events,
    shot_is_on_target,
)

FILM_NOTE = (
    "Film action tags from broadcast spotting (SoccerNet-style). "
    "This is not the match sheet — xG, PPDA, pass accuracy, progressive passes, "
    "and aerial duels come from StatsBomb event import or open-data match views."
)


def stats_from_video_events(
    *,
    job_id: str,
    probe: dict[str, Any],
    events: list[dict[str, Any]],
    detector: dict[str, Any] | None = None,
) -> dict[str, Any]:
    counts = Counter(e["label"] for e in events)
    passes = sum(1 for e in events if is_pass(event_code(e)) and not is_restart(event_code(e)))
    shots = sum(1 for e in events if is_shot(event_code(e)))
    shots_on_target = sum(
        1
        for e in events
        if is_shot(event_code(e))
        and shot_is_on_target(
            detail=e.get("detail"),
            outcome=e.get("outcome"),
            on_target=e.get("on_target"),
            code=event_code(e),
        )
    )
    tackles = counts["Player Successful Tackle"]
    blocks = counts["Ball Player Block"]
    headers = counts["Header"]
    drives = counts["Drive"]
    outs = counts["Out"]
    goals = counts["Goal"]

    team_names = []
    for event in events:
        for key in ("team", "team_name", "side", "team_id"):
            value = event.get(key)
            if value is None or str(value) in {"", "nan"}:
                continue
            name = str(value)
            if name not in team_names:
                team_names.append(name)
            break
    duration = float(probe.get("duration_sec") or 0.0)
    per90 = (5400.0 / duration) if duration > 1 else None
    backends = {e.get("detector") for e in events if e.get("detector")}
    if detector and detector.get("backend"):
        backends.add(detector["backend"])
    method = "yolo-person-ball-spotter-v1" if "yolo" in backends else "opencv-hog-motion-spotter-v0"

    def rate(n: int) -> float | None:
        if per90 is None:
            return None
        return round(n * per90, 2)

    payload = {
        "source": {
            "provider": "uploaded-video",
            "quality": "film_tags",
            "kind": "film_tags",
            "approximate": True,
            "method": method,
            "detector": detector or {"backend": "opencv-hog"},
            "taxonomy": "SoccerNet Ball Action Spotting (12 classes)",
            "note": FILM_NOTE,
            # Keep warning for older clients; same content as note.
            "warning": FILM_NOTE,
            "sheet": {
                "path": "/import",
                "also": "/",
                "metrics": [
                    "xg",
                    "ppda",
                    "pass_accuracy",
                    "progressive_passes",
                    "aerial_duels",
                    "possession_pct",
                ],
            },
            "job_id": job_id,
            "scope": "full_match",
        },
        "definitions": {
            "events": (
                "SoccerNet-style ball actions spotted across the full match "
                "(default sample 0.5 fps, up to 150 minutes)."
            ),
            "passes": DEFINITION_TEXT["passes"],
            "shots": DEFINITION_TEXT["shots"],
            "shots_on_target": DEFINITION_TEXT["shots_on_target"],
            "tackles": "Player Successful Tackle tags only (no lost tackles).",
            "headers": "Header tags (ball-action class — not aerial duels won/lost).",
            "drives": "Drive tags (ball progression moments in the film).",
            "blocks": "Ball Player Block tags.",
            "possession_pct": DEFINITION_TEXT["possession_pct"],
        },
        "match": {
            "job_id": job_id,
            "filename": probe.get("filename"),
            "duration_sec": probe.get("duration_sec"),
            "duration_min": (
                round(float(probe["duration_sec"]) / 60.0, 1)
                if probe.get("duration_sec")
                else None
            ),
            "width": probe.get("width"),
            "height": probe.get("height"),
            "fps": probe.get("fps"),
            "scope": "full_match",
        },
        # Film-tag totals only — never pad with null sheet metrics.
        "totals": {
            "events": len(events),
            "goals": goals,
            "shots": shots,
            "shots_on_target": shots_on_target,
            "passes": passes,
            "drives": drives,
            "headers": headers,
            "tackles": tackles,
            "blocks": blocks,
            "outs": outs,
            "crosses": counts["Cross"],
            "high_passes": counts["High Pass"],
            "throw_ins": counts["Throw In"],
            "free_kicks": counts["Free Kick"],
        },
        "per_90": {
            "shots": rate(shots),
            "passes": rate(passes),
            "tackles": rate(tackles),
            "headers": rate(headers),
            "drives": rate(drives),
        },
        "label_counts": {
            k: int(counts.get(k, 0))
            for k in (
                "Pass",
                "Drive",
                "Header",
                "High Pass",
                "Out",
                "Cross",
                "Throw In",
                "Shot",
                "Ball Player Block",
                "Player Successful Tackle",
                "Free Kick",
                "Goal",
            )
        },
        "timeline": events[:500],
    }
    if team_names:
        payload["teams"] = [
            {
                "team": name,
                "possession_pct": possession_from_events(events, name),
            }
            for name in team_names
        ]
    return payload
