"""Shared StatMan definitions for match statistics.

Every engine counts passes, pass accuracy, possession, progressive passes,
shots, shots on target, xG, saves, free kicks inside 30 m, and PPDA through
this module. Pitch coordinates are converted to metres on a 105 × 68 m pitch
that attacks toward x = 105.
"""

from __future__ import annotations

import math
import re
from typing import Any, Iterable, Mapping, Sequence

PITCH_LENGTH_M = 105.0
PITCH_WIDTH_M = 68.0
GOAL_X_M = 105.0
GOAL_Y_M = 34.0
GOAL_WIDTH_M = 7.32

PROGRESSIVE_MIN_SHRINK_M = 10.0
PROGRESSIVE_END_RATIO = 0.75

PPDA_OPP_PASS_MAX_X = 0.60
PPDA_DEF_MIN_X = 0.40

SAVE_LOOKBACK_SEC = 4.0
FREE_KICK_ZONE_M = 30.0
BALL_IN_PLAY_MAX_GAP_SEC = 10.0

STOPPAGE_CODES = frozenset(
    {
        "OUT",
        "FOUL",
        "OFFSIDE",
        "STOPPAGE",
        "HALF END",
        "HALF_END",
        "HALF START",
        "HALF_START",
    }
)

PENALTY_XG = 0.76
HEADER_XG_FACTOR = 0.6
XG_FALLBACK = 0.08

# Open-play passes. Restarts stay in their own counts.
PASS_CODES = frozenset(
    {
        "PASS",
        "GK_PASS",
        "CROSS",
        "THROUGH",
        "LONG",
        "CUTBACK",
        "HIGH PASS",
        "HIGH_PASS",
    }
)
RESTART_CODES = frozenset(
    {
        "THROW",
        "THROW_IN",
        "THROW IN",
        "FK",
        "FREE_KICK",
        "FREE KICK",
        "CORNER",
        "GOALKICK",
        "GOAL_KICK",
        "GOAL KICK",
        "KICKOFF",
        "KICK_OFF",
        "KICK OFF",
        "PEN",
        "PENALTY",
    }
)
PROGRESSIVE_EXCLUDED_CODES = frozenset(
    {
        "THROW",
        "THROW_IN",
        "THROW IN",
        "FK",
        "FREE_KICK",
        "FREE KICK",
        "CORNER",
    }
)
SHOT_CODES = frozenset({"SHOT", "GOAL", "SHOT_PENALTY", "SHOT_FREEKICK"})
ON_BALL_CODES = frozenset(
    {
        *PASS_CODES,
        *RESTART_CODES,
        *SHOT_CODES,
        "CARRY",
        "DRIBBLE",
        "TAKE_ON",
        "TAKEON",
        "DRIVE",
    }
)

_WORD = re.compile(r"[A-Z0-9]+")


DEFINITION_TEXT: dict[str, str] = {
    "passes": (
        "Open-play passes: PASS, GK_PASS, CROSS, THROUGH, LONG, and CUTBACK. "
        "Throw-ins, free kicks, corners, goal kicks, kick-offs, and penalties "
        "are restarts and are not passes."
    ),
    "pass_accuracy": "Completed open-play passes / attempted open-play passes × 100.",
    "possession_pct": (
        "Team share of ball-in-play time. Time is the gap between consecutive "
        "live events, attributed to the team of the earlier event. A gap counts "
        "only when it is greater than 0 and at most 10 seconds. Stoppages are excluded."
    ),
    "progressive_passes": (
        "A pass whose distance to goal shrinks by at least 10 m and whose end "
        "distance is at most 0.75 of the start distance. Throw-ins, free kicks, "
        "and corners are not progressive passes."
    ),
    "shots": "Shot attempts. A GOAL tag is a shot.",
    "shots_on_target": (
        "Shots that are on target. A shot with GOAL is on target even when the "
        "detail does not also say ON."
    ),
    "shot_accuracy": "Shots on target / shots × 100.",
    "xg": (
        "Provided shot xG when present. A missing xG uses the shared geometric "
        "fallback (penalty 0.76, header × 0.6, otherwise distance and angle; "
        "0.08 when geometry is missing). Missing xG is never treated as 0.0."
    ),
    "saves": (
        "A SAVE counts only when an opponent shot precedes it within "
        f"{SAVE_LOOKBACK_SEC:.0f} seconds. Claims and catches are not saves."
    ),
    "free_kicks_30m": (
        "Free kicks whose distance from goal is at most 30 m. A free kick with "
        "no coordinates is not counted."
    ),
    "ppda": (
        "Opponent open-play passes in the opponent's own 60% of the pitch, "
        "divided by this team's tackles, interceptions, fouls, and won duels "
        "from 40% of the pitch onward. Restarts are not opponent passes. "
        "Lost or uncontested duels are not defensive actions. Lower = more press."
    ),
}


def normalize_code(value: Any) -> str:
    text = str(value or "").strip().upper().replace("-", " ")
    text = re.sub(r"\s+", " ", text)
    return text


def _code_keys(value: Any) -> set[str]:
    raw = normalize_code(value)
    if not raw:
        return set()
    return {raw, raw.replace(" ", "_"), raw.replace(" ", "")}


def event_code(event: Mapping[str, Any] | None) -> str:
    if not event:
        return ""
    for key in ("code", "event_code", "label", "type", "type_name"):
        value = event.get(key)
        if value is None or value == "":
            continue
        if isinstance(value, dict):
            name = value.get("name")
            if name:
                return normalize_code(name)
            continue
        return normalize_code(value)
    return ""


def is_pass(code: Any) -> bool:
    keys = _code_keys(code)
    return bool(keys & PASS_CODES) or normalize_code(code) in PASS_CODES


def is_restart(code: Any) -> bool:
    return bool(_code_keys(code) & RESTART_CODES)


def is_shot(code: Any) -> bool:
    return bool(_code_keys(code) & SHOT_CODES)


def is_on_ball(code: Any) -> bool:
    return bool(_code_keys(code) & ON_BALL_CODES) or is_pass(code) or is_restart(code) or is_shot(code)


def event_is_on_ball(event: Mapping[str, Any] | None) -> bool:
    """True for an on-ball event from autotag, film, or StatsBomb."""
    if not event:
        return False
    if is_on_ball(event_code(event)):
        return True
    # StatsBomb names that are not already in the shared code sets.
    return normalize_code(event.get("type_name")) in {"PASS", "SHOT", "CARRY", "DRIBBLE"}


def is_progressive_excluded(code: Any) -> bool:
    return bool(_code_keys(code) & PROGRESSIVE_EXCLUDED_CODES)


def detail_words(detail: Any) -> set[str]:
    return set(_WORD.findall(str(detail or "").upper()))


def pass_completed(event: Mapping[str, Any] | None) -> bool:
    if not event:
        return False
    outcome = event.get("outcome")
    if outcome is None and isinstance(event.get("attributes"), dict):
        outcome = event["attributes"].get("outcome")
    if outcome is None:
        result = event.get("result_name") or event.get("result")
        if result is not None:
            outcome = result
    if isinstance(outcome, dict):
        outcome = outcome.get("name")
    if outcome is None:
        # StatsBomb completed passes omit outcome.
        if event.get("completed") is True or event.get("success") is True:
            return True
        if event.get("completed") is False or event.get("success") is False:
            return False
        words = detail_words(event.get("detail"))
        if "FAIL" in words or "INCOMPLETE" in words:
            return False
        if "OK" in words or "COMPLETE" in words:
            return True
        return False
    text = str(outcome).strip().lower()
    if text in {"", "ok", "success", "successful", "complete", "completed", "goal", "won"}:
        return True
    if text in {"fail", "failed", "incomplete", "unsuccessful", "lost", "out"}:
        return False
    return text in {"success", "ok"}


def pass_accuracy(completed: int, attempted: int) -> float | None:
    if attempted <= 0:
        return None
    return round(100.0 * float(completed) / float(attempted), 1)


def possession_pct(team_time: float, total_time: float) -> float | None:
    if total_time <= 0:
        return None
    return round(100.0 * float(team_time) / float(total_time), 1)


def _event_matches_team(event: Mapping[str, Any], team: Any) -> bool:
    team_key = str(team)
    for key in ("team", "team_name", "side", "team_id"):
        value = event.get(key)
        if value is None:
            continue
        text = str(value)
        if text in {"", "nan", "None"}:
            continue
        if text == team_key:
            return True
    return False


def event_time_sec(event: Mapping[str, Any] | None) -> float | None:
    """Match clock in seconds, when the event carries one."""
    if not event:
        return None
    for key in ("time_sec", "t_match_seconds", "time_seconds", "t"):
        value = event.get(key)
        if value is None or value == "":
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    minute = event.get("minute")
    second = event.get("second")
    if minute is not None and second is not None:
        try:
            period = int(event.get("period_id") or event.get("period") or 1)
            return float((period - 1) * 45 * 60 + int(minute) * 60 + float(second))
        except (TypeError, ValueError):
            return None
    return None


def is_stoppage(event: Mapping[str, Any] | None) -> bool:
    if not event:
        return False
    code = event_code(event)
    if bool(_code_keys(code) & STOPPAGE_CODES) or normalize_code(code) in STOPPAGE_CODES:
        return True
    detail = normalize_code(event.get("detail"))
    return "STOPPAGE" in detail or detail in STOPPAGE_CODES


def _event_has_team(event: Mapping[str, Any]) -> bool:
    for key in ("team", "team_name", "side", "team_id"):
        value = event.get(key)
        if value is None:
            continue
        if str(value) not in {"", "nan", "None"}:
            return True
    return False


def possession_from_events(
    events: Sequence[Mapping[str, Any]],
    team: Any,
) -> float | None:
    """Shared possession: ball-in-play time between consecutive live events."""
    live: list[tuple[float, Mapping[str, Any]]] = []
    for event in events:
        if is_stoppage(event) or not _event_has_team(event):
            continue
        when = event_time_sec(event)
        if when is None:
            continue
        live.append((when, event))
    live.sort(key=lambda item: item[0])

    team_time = 0.0
    total_time = 0.0
    for (start, earlier), (end, _later) in zip(live, live[1:]):
        gap = end - start
        if gap <= 0 or gap > BALL_IN_PLAY_MAX_GAP_SEC:
            continue
        total_time += gap
        if _event_matches_team(earlier, team):
            team_time += gap
    return possession_pct(team_time, total_time)


def pitch_scale(pitch: str) -> tuple[float, float, float, float]:
    """Return (length, width, goal_x, goal_y) in the source pitch units."""
    name = (pitch or "metres").strip().lower()
    if name in {"statsbomb", "sb"}:
        return 120.0, 80.0, 120.0, 40.0
    if name in {"percent", "pct", "opta"}:
        return 100.0, 100.0, 100.0, 50.0
    return PITCH_LENGTH_M, PITCH_WIDTH_M, GOAL_X_M, GOAL_Y_M


def to_metres(x: float, y: float, *, pitch: str = "metres") -> tuple[float, float]:
    length, width, _, _ = pitch_scale(pitch)
    return (float(x) * PITCH_LENGTH_M / length, float(y) * PITCH_WIDTH_M / width)


def goal_distance_m(x: float, y: float, *, pitch: str = "metres") -> float:
    mx, my = to_metres(x, y, pitch=pitch)
    return math.hypot(GOAL_X_M - mx, GOAL_Y_M - my)


def goal_angle_rad(x: float, y: float, *, pitch: str = "metres") -> float:
    mx, my = to_metres(x, y, pitch=pitch)
    left = math.atan2((GOAL_Y_M - GOAL_WIDTH_M / 2.0) - my, GOAL_X_M - mx)
    right = math.atan2((GOAL_Y_M + GOAL_WIDTH_M / 2.0) - my, GOAL_X_M - mx)
    return abs(right - left)


def is_progressive_pass(
    start_x: float | None,
    start_y: float | None,
    end_x: float | None,
    end_y: float | None,
    *,
    code: Any = "PASS",
    pitch: str = "metres",
) -> bool:
    """XML progressive-pass rule on goal distance."""
    if is_progressive_excluded(code) or is_restart(code):
        return False
    if None in (start_x, start_y, end_x, end_y):
        return False
    start_d = goal_distance_m(float(start_x), float(start_y), pitch=pitch)
    end_d = goal_distance_m(float(end_x), float(end_y), pitch=pitch)
    if start_d <= 0:
        return False
    shrink = start_d - end_d
    return shrink >= PROGRESSIVE_MIN_SHRINK_M and end_d <= PROGRESSIVE_END_RATIO * start_d


def shot_is_on_target(
    *,
    detail: Any = None,
    outcome: Any = None,
    on_target: Any = None,
    code: Any = None,
) -> bool:
    """GOAL counts as on target even when the detail does not also say ON."""
    if on_target is True:
        return True
    if isinstance(outcome, dict):
        outcome = outcome.get("name")
    words = detail_words(detail) | detail_words(outcome) | detail_words(code)
    if "GOAL" in words:
        return True
    if "ON" in words:
        return True
    outcome_text = str(outcome or "").strip().lower()
    if outcome_text in {"goal", "saved", "saved to post", "saved to post"}:
        return True
    if outcome_text in {"off t", "wayward", "post", "blocked", "off target"}:
        return False
    return False


def geometric_xg(
    *,
    x: float | None = None,
    y: float | None = None,
    distance_m: float | None = None,
    angle_rad: float | None = None,
    pitch: str = "metres",
    penalty: bool = False,
    header: bool = False,
) -> float:
    """Shared geometric xG used when a shot has no provided xG."""
    if penalty:
        value = PENALTY_XG
    elif distance_m is None and (x is None or y is None):
        value = XG_FALLBACK
    else:
        if distance_m is None:
            distance_m = goal_distance_m(float(x), float(y), pitch=pitch)
        if angle_rad is None and x is not None and y is not None:
            angle_rad = goal_angle_rad(float(x), float(y), pitch=pitch)
        if angle_rad is None:
            angle_rad = 0.25
        # Closer and more central shots score higher. Missing geometry uses 0.08.
        logit = -0.35 + 2.6 * float(angle_rad) - 0.09 * float(distance_m)
        value = 1.0 / (1.0 + math.exp(-logit))
        value = min(0.95, max(0.01, value))
    if header:
        value *= HEADER_XG_FACTOR
    return round(float(value), 3)


def shot_xg(
    provided: Any = None,
    *,
    x: float | None = None,
    y: float | None = None,
    distance_m: float | None = None,
    pitch: str = "metres",
    penalty: bool = False,
    header: bool = False,
) -> float:
    """Use provided xG when it is a real number; otherwise the geometric fallback."""
    if provided is not None and provided != "":
        try:
            number = float(provided)
        except (TypeError, ValueError):
            number = None
        else:
            if math.isfinite(number):
                return round(number, 3)
    return geometric_xg(
        x=x,
        y=y,
        distance_m=distance_m,
        pitch=pitch,
        penalty=penalty,
        header=header,
    )


def free_kick_inside_30m(
    x: float | None,
    y: float | None,
    *,
    pitch: str = "metres",
) -> bool:
    if x is None or y is None:
        return False
    return goal_distance_m(float(x), float(y), pitch=pitch) <= FREE_KICK_ZONE_M


def _event_time(event: Mapping[str, Any]) -> float | None:
    for key in ("time_sec", "t", "timestamp_sec", "second"):
        if event.get(key) is not None:
            try:
                return float(event[key])
            except (TypeError, ValueError):
                return None
    return None


def _event_team(event: Mapping[str, Any]) -> str:
    for key in ("team", "team_name", "side"):
        if event.get(key) is not None:
            return str(event[key])
    if event.get("team_id") is not None:
        return str(event["team_id"])
    return ""


def is_save_event(event: Mapping[str, Any]) -> bool:
    code = event_code(event)
    if not (_code_keys(code) & {"SAVE", "GK_SAVE", "GK SAVE"}):
        return False
    words = detail_words(event.get("detail"))
    if "CLAIM" in words or "CATCH" in words:
        return False
    return True


def save_follows_opponent_shot(
    save: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    *,
    lookback_sec: float = SAVE_LOOKBACK_SEC,
) -> bool:
    """True when an opponent shot occurs in the lookback window before the save."""
    if not is_save_event(save):
        return False
    save_t = _event_time(save)
    save_team = _event_team(save)
    if save_t is None:
        return False
    for event in events:
        if event is save:
            continue
        if not is_shot(event_code(event)):
            continue
        shot_team = _event_team(event)
        if save_team and shot_team and shot_team == save_team:
            continue
        shot_t = _event_time(event)
        if shot_t is None:
            continue
        dt = save_t - shot_t
        if 0.0 <= dt <= lookback_sec:
            return True
    return False


def count_saves(
    events: Sequence[Mapping[str, Any]],
    *,
    team: str | None = None,
    lookback_sec: float = SAVE_LOOKBACK_SEC,
) -> int:
    n = 0
    for event in events:
        if team is not None and _event_team(event) not in {"", str(team)}:
            continue
        if save_follows_opponent_shot(event, events, lookback_sec=lookback_sec):
            n += 1
    return n


def _coord(event: Mapping[str, Any], *keys: str) -> float | None:
    for key in keys:
        if event.get(key) is not None:
            try:
                return float(event[key])
            except (TypeError, ValueError):
                continue
    return None


def event_start_xy(event: Mapping[str, Any]) -> tuple[float | None, float | None]:
    x = _coord(event, "x1", "start_x", "x")
    y = _coord(event, "y1", "start_y", "y")
    loc = event.get("location")
    if (x is None or y is None) and isinstance(loc, (list, tuple)) and len(loc) >= 2:
        try:
            x = float(loc[0]) if x is None else x
            y = float(loc[1]) if y is None else y
        except (TypeError, ValueError):
            pass
    return x, y


def event_end_xy(event: Mapping[str, Any]) -> tuple[float | None, float | None]:
    x = _coord(event, "x2", "end_x")
    y = _coord(event, "y2", "end_y")
    end = event.get("end_location")
    if (x is None or y is None) and isinstance(end, (list, tuple)) and len(end) >= 2:
        try:
            x = float(end[0]) if x is None else x
            y = float(end[1]) if y is None else y
        except (TypeError, ValueError):
            pass
    return x, y


def x_fraction(x: float, *, pitch: str = "metres") -> float:
    length, _, _, _ = pitch_scale(pitch)
    if length <= 0:
        return 0.0
    return float(x) / length


def is_ppda_opponent_pass(
    event: Mapping[str, Any],
    *,
    pitch: str = "metres",
) -> bool:
    code = event_code(event)
    if not is_pass(code) or is_restart(code):
        return False
    x, _ = event_start_xy(event)
    if x is None:
        return False
    return x_fraction(x, pitch=pitch) < PPDA_OPP_PASS_MAX_X


def _duel_won(event: Mapping[str, Any]) -> bool:
    outcome = event.get("outcome") or event.get("result_name") or event.get("result")
    if isinstance(outcome, dict):
        outcome = outcome.get("name")
    text = str(outcome or "").strip().lower()
    if text in {"won", "success", "success in play", "success out", "ok", "complete"}:
        return True
    words = detail_words(event.get("detail"))
    return "WON" in words or "WIN" in words


def is_ppda_defensive_action(
    event: Mapping[str, Any],
    *,
    pitch: str = "metres",
) -> bool:
    code = event_code(event)
    keys = _code_keys(code)
    won_duel = bool(keys & {"DUEL", "AERIAL", "GROUND_DUEL", "AERIAL_DUEL"}) and _duel_won(event)
    named = bool(
        keys
        & {
            "TACKLE",
            "INTERCEPT",
            "INTERCEPTION",
            "FOUL",
            "PLAYER SUCCESSFUL TACKLE",
        }
    ) or won_duel
    if "TACKLE" in normalize_code(code):
        named = True
    if not named:
        return False
    x, _ = event_start_xy(event)
    if x is None:
        return False
    return x_fraction(x, pitch=pitch) >= PPDA_DEF_MIN_X


def ppda(
    opponent_passes: int,
    defensive_actions: int,
    *,
    digits: int = 3,
) -> float | None:
    if defensive_actions <= 0:
        return None
    return round(float(opponent_passes) / float(defensive_actions), digits)


def ppda_from_events(
    team_events: Sequence[Mapping[str, Any]],
    opponent_events: Sequence[Mapping[str, Any]],
    *,
    pitch: str = "metres",
    digits: int = 3,
) -> float | None:
    opp_passes = sum(1 for event in opponent_events if is_ppda_opponent_pass(event, pitch=pitch))
    def_actions = sum(1 for event in team_events if is_ppda_defensive_action(event, pitch=pitch))
    return ppda(opp_passes, def_actions, digits=digits)


def count_open_play_passes(events: Iterable[Mapping[str, Any]]) -> tuple[int, int]:
    attempted = 0
    completed = 0
    for event in events:
        if not is_pass(event_code(event)):
            continue
        attempted += 1
        if pass_completed(event):
            completed += 1
    return attempted, completed
