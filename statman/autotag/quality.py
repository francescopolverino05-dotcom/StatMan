"""Structural quality checks for auto-tag clip output.

A clip passes when the payload is valid JSON or the pipe-separated log
format, every event uses a known code, and every timestamp sits inside the
clip window. Quiet clips, stoppage windows, and low pass counts pass with
no retry. Event-count quotas are not used.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from statman.autotag.taxonomy import CODES, CORE_CODES, EVENT_TYPES, EXTRA_CODES, clock_to_seconds
from statman.definitions import PASS_CODES, RESTART_CODES, SHOT_CODES, STOPPAGE_CODES, normalize_code

RETAG_MAX_DEFAULT = 1
JOB_MAX_COST_DEFAULT = 4.0

VALID_CODES = frozenset(
    {normalize_code(code) for code in CODES}
    | {normalize_code(code) for code in CORE_CODES}
    | {normalize_code(code) for code in EXTRA_CODES}
    | {normalize_code(code) for code in EVENT_TYPES}
    | {normalize_code(code) for code in PASS_CODES}
    | {normalize_code(code) for code in RESTART_CODES}
    | {normalize_code(code) for code in SHOT_CODES}
    | {normalize_code(code) for code in STOPPAGE_CODES}
    | {
        "PASS",
        "CROSS",
        "SHOT",
        "SAVE",
        "TACKLE",
        "INTERCEPT",
        "INTERCEPTION",
        "AERIAL",
        "DUEL",
        "FOUL",
        "CARD",
        "YELLOW",
        "RED",
        "CORNER",
        "FK",
        "THROW",
        "GOALKICK",
        "GK_PASS",
        "GK PASS",
        "CLEAR",
        "CLEARANCE",
        "RECOVERY",
        "LOST",
        "GAP",
        "GOAL",
        "OUT",
        "OFFSIDE",
        "KICKOFF",
        "PEN",
        "SUB",
        "REPLAY",
    }
)

FIXABLE = {"parse_failure", "invalid_code", "clock_outside_clip", "invalid_event"}
NOT_FIXABLE: set[str] = set()

_LOG_LINE = re.compile(
    r"^(?P<clock>\d{1,3}(?::\d{2}){1,2}(?:\+\d+(?::\d{2})?)?|\d+(?:\.\d+)?)"
    r"\|(?P<team>[^|]*)\|(?P<code>[^|]*)\|(?P<player>[^|]*)\|(?P<shirt>[^|]*)\|"
    r"(?P<outcome>[^|]*)\|(?P<start>[^|]*)\|(?P<end>[^|]*)\|(?P<detail>[^|]*)\|(?P<confidence>.*)$"
)


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    try:
        return float(raw) if raw else float(default)
    except ValueError:
        return float(default)


def thresholds() -> dict[str, float]:
    """Structural QA has no event-count quotas."""
    return {}


def enabled() -> bool:
    return os.environ.get("STATMAN_QUALITY", "on").strip().lower() not in {"off", "0", "false", "no"}


def retag_max() -> int:
    return max(0, int(_env_float("STATMAN_RETAG_MAX", RETAG_MAX_DEFAULT)))


def job_max_cost() -> float:
    return _env_float("STATMAN_JOB_MAX_COST", JOB_MAX_COST_DEFAULT)


def _num(v: Any) -> float | None:
    try:
        return None if v is None or v == "" else float(v)
    except (TypeError, ValueError):
        return None


def _code(e: dict[str, Any]) -> str:
    raw = e.get("code") or e.get("event_code") or e.get("type") or e.get("label") or ""
    if isinstance(raw, dict):
        raw = raw.get("name") or ""
    return normalize_code(raw)


def _issue(code: str, message: str, hint: str) -> dict[str, Any]:
    return {"code": code, "message": message, "hint": hint, "fixable": code not in NOT_FIXABLE}


def fixable_issues(q: dict[str, Any]) -> list[dict[str, Any]]:
    return [i for i in q.get("hard") or [] if i.get("fixable", i.get("code") not in NOT_FIXABLE)]


def unfixable_issues(q: dict[str, Any]) -> list[dict[str, Any]]:
    return [i for i in q.get("hard") or [] if not i.get("fixable", i.get("code") not in NOT_FIXABLE)]


def retag_worthwhile(q: dict[str, Any]) -> bool:
    """Re-tag only when structural QA failed. Quiet clips never retry."""
    return not q.get("passed") and bool(fixable_issues(q))


def _parse_xy(text: str) -> tuple[float | None, float | None]:
    parts = [p.strip() for p in str(text or "").split(",")]
    if len(parts) != 2:
        return None, None
    return _num(parts[0]), _num(parts[1])


def parse_log_format(text: str) -> list[dict[str, Any]]:
    """Parse pipe-separated clip logs: clock|team|code|player|shirt|outcome|x,y|x2,y2|detail|conf."""

    events: list[dict[str, Any]] = []
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = _LOG_LINE.match(line)
        if not match:
            raise ValueError(f"invalid log line: {line}")
        clock = match.group("clock")
        x1, y1 = _parse_xy(match.group("start"))
        x2, y2 = _parse_xy(match.group("end"))
        events.append(
            {
                "clock": clock,
                "team": match.group("team").strip() or None,
                "code": match.group("code").strip().upper() or None,
                "player": match.group("player").strip() or None,
                "shirt": match.group("shirt").strip() or None,
                "outcome": match.group("outcome").strip() or None,
                "x": x1,
                "y": y1,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "detail": match.group("detail").strip() or None,
                "confidence": _num(match.group("confidence")),
            }
        )
    return events


def parse_clip_output(payload: Any) -> tuple[list[dict[str, Any]] | None, str | None]:
    """Return ``(events, error)``. ``events`` is a list when JSON or log format is valid."""

    if payload is None:
        return None, "no output"
    if isinstance(payload, list):
        if all(isinstance(item, dict) for item in payload):
            return [dict(item) for item in payload], None
        return None, "event list contains a non-object"
    if isinstance(payload, dict):
        events = payload.get("events")
        if isinstance(events, list) and all(isinstance(item, dict) for item in events):
            return [dict(item) for item in events], None
        return None, "JSON object is missing an events list"
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode("utf-8", errors="replace")
    if not isinstance(payload, str):
        return None, "unsupported payload type"
    text = payload.strip()
    if not text:
        return [], None
    if text[0] in "{[":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            return None, f"invalid JSON ({exc})"
        return parse_clip_output(data)
    try:
        return parse_log_format(text), None
    except ValueError as exc:
        return None, str(exc)


def _event_time(event: dict[str, Any], duration: float, clip_start: float = 0.0) -> float | None:
    for key in ("t_clip_seconds", "t", "time_sec", "t_match_seconds"):
        value = _num(event.get(key))
        if value is not None:
            if key in {"time_sec", "t_match_seconds"} and clip_start:
                return value - clip_start
            return value
    clock = event.get("clock")
    if clock is None or clock == "":
        return None
    secs = clock_to_seconds(clock)
    if secs is None:
        as_float = _num(clock)
        return as_float
    if clip_start and secs >= clip_start - 1.0:
        return secs - clip_start
    if 0.0 <= secs <= duration + 1.0:
        return secs
    return secs - clip_start


def check_clip(
    events: list[dict[str, Any]] | None,
    duration: float,
    *,
    error: str | None = None,
    th: dict[str, float] | None = None,
    lineup_given: bool = False,
    clip_start: float = 0.0,
    raw: Any = None,
) -> dict[str, Any]:
    """Structural QA only: format, event codes, timestamps within clip bounds."""

    del th, lineup_given
    hard: list[dict[str, Any]] = []
    soft: list[dict[str, Any]] = []
    duration = float(duration or 60.0)

    if raw is not None and events is None and error is None:
        events, error = parse_clip_output(raw)

    if error is not None or events is None:
        hard.append(
            _issue(
                "parse_failure",
                f"no valid JSON or log event list ({error or 'no output'})",
                'answer with valid JSON {"events": [...]} or the pipe-separated log format',
            )
        )
        return {"score": 0.0, "passed": False, "hard": hard, "soft": soft, "stats": {"events": 0}}

    stats = {"events": len(events), "passes": 0, "failed_passes": 0, "gaps": 0}
    slack = 1.0
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            hard.append(_issue("invalid_event", f"event {index} is not an object", "each event must be an object"))
            continue
        code = _code(event)
        if not code:
            hard.append(_issue("invalid_code", f"event {index} has no event code", "every event needs a known code"))
        elif code not in VALID_CODES and code.replace(" ", "_") not in VALID_CODES:
            hard.append(_issue("invalid_code", f"event {index} has unknown code {code}", "use a known event code"))
        if code in {"PASS", "CROSS", "GK_PASS", "GK PASS"}:
            stats["passes"] += 1
        if code == "GAP":
            stats["gaps"] += 1
        t = _event_time(event, duration, clip_start=clip_start)
        if t is None:
            hard.append(
                _issue(
                    "clock_outside_clip",
                    f"event {index} has no timestamp",
                    "every event needs a timestamp inside the clip window",
                )
            )
            continue
        if event.get("clock_outside") or t < -slack or t > duration + slack:
            hard.append(
                _issue(
                    "clock_outside_clip",
                    f"event {index} timestamp {t:.2f}s is outside the clip (0-{duration:.2f}s)",
                    "keep every timestamp inside the clip start and end",
                )
            )

    score = max(0.0, 100.0 - 25.0 * len(hard) - 5.0 * len(soft))
    return {"score": score, "passed": not hard, "hard": hard, "soft": soft, "stats": stats}


def rank(q: dict[str, Any]) -> tuple:
    """Sort key for picking the best attempt: score, then fewer hard issues."""
    return (q["score"], -len(q["hard"]), q["stats"].get("events", 0))


def corrective_text(q: dict[str, Any], attempt: int) -> str:
    lines = [f"CORRECTION (re-tag attempt {attempt}): your previous answer for this clip failed structural checks."]
    issues = fixable_issues(q) + [i for i in q["soft"] if i.get("fixable", True)]
    lines += [f"- {i['hint']}." for i in issues]
    lines.append("Return valid JSON or the log format, with known event codes and timestamps inside the clip.")
    return "\n".join(lines)


def issue_summary(q: dict[str, Any]) -> str:
    parts = [i["message"] + ("" if i.get("fixable", True) else " [not retag-fixable]") for i in q["hard"]]
    return "; ".join(parts)


def warning_summary(q: dict[str, Any]) -> str:
    return "; ".join(i["message"] for i in q.get("soft") or [])
