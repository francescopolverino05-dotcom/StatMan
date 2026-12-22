"""Lock the shared StatMan stat definitions."""

from __future__ import annotations

from statman.autotag.stats import team_stats
from statman.definitions import (
    XG_FALLBACK,
    count_saves,
    free_kick_inside_30m,
    geometric_xg,
    is_pass,
    is_progressive_pass,
    is_restart,
    pass_accuracy,
    possession_from_events,
    possession_pct,
    ppda_from_events,
    shot_is_on_target,
    shot_xg,
)
from statman.video.stats_from_events import stats_from_video_events


def test_passes_exclude_restarts_and_include_crosses():
    assert is_pass("PASS")
    assert is_pass("CROSS")
    assert is_pass("High Pass")
    assert is_restart("THROW")
    assert is_restart("Free Kick")
    assert not is_pass("THROW")
    assert not is_pass("CORNER")
    assert not is_pass("FK")
    assert pass_accuracy(8, 10) == 80.0
    assert possession_pct(40, 100) == 40.0


def test_possession_is_ball_in_play_time_excluding_stoppages():
    events = [
        {"label": "Pass", "team": "home", "time_sec": 0.0},
        {"label": "Pass", "team": "home", "time_sec": 4.0},
        {"label": "Pass", "team": "away", "time_sec": 7.0},
        {"label": "Out", "team": "away", "time_sec": 8.0},
        {"label": "Pass", "team": "away", "time_sec": 20.0},
        {"label": "Pass", "team": "home", "time_sec": 24.0},
        {"label": "Pass", "team": "home", "time_sec": 40.0},
    ]
    # Live gaps: 4s home, 3s home, then 4s away. The Out stoppage and the 16s gap are excluded.
    assert possession_from_events(events, "home") == 63.6
    assert possession_from_events(events, "away") == 36.4


def test_progressive_pass_uses_goal_distance_rule():
    # 20 m closer, end distance is half the start distance.
    assert is_progressive_pass(70.0, 34.0, 90.0, 34.0, code="PASS", pitch="metres")
    # Shrinks by less than 10 m.
    assert not is_progressive_pass(70.0, 34.0, 78.0, 34.0, code="PASS", pitch="metres")
    # Shrinks by 10 m but end distance stays above 0.75 of start.
    assert not is_progressive_pass(40.0, 34.0, 50.0, 34.0, code="PASS", pitch="metres")
    for code in ("THROW", "FK", "CORNER", "Throw In", "Free Kick"):
        assert not is_progressive_pass(70.0, 34.0, 95.0, 34.0, code=code, pitch="metres")


def test_goal_shot_is_on_target_without_the_word_on():
    assert shot_is_on_target(detail="GOAL", code="SHOT")
    assert shot_is_on_target(detail="ON", code="SHOT")
    assert not shot_is_on_target(detail="OFF", code="SHOT")
    assert not shot_is_on_target(detail="BLOCKED", code="SHOT")


def test_missing_xg_uses_geometric_fallback_not_zero():
    assert shot_xg(None) == XG_FALLBACK
    assert shot_xg("") == XG_FALLBACK
    assert geometric_xg() == 0.08
    assert shot_xg(0.31) == 0.31
    close = shot_xg(None, x=99.0, y=34.0, pitch="metres")
    far = shot_xg(None, x=70.0, y=34.0, pitch="metres")
    assert close > far > 0.0
    assert shot_xg(None, penalty=True) == 0.76
    headed = shot_xg(None, x=94.0, y=34.0, pitch="metres", header=True)
    plain = shot_xg(None, x=94.0, y=34.0, pitch="metres")
    assert headed == round(plain * 0.6, 3)


def test_save_requires_preceding_opponent_shot():
    events = [
        {"code": "SHOT", "team": "away", "time_sec": 10.0, "detail": "ON"},
        {"code": "SAVE", "team": "home", "time_sec": 12.0},
        {"code": "SAVE", "team": "home", "time_sec": 40.0},
        {"code": "SAVE", "team": "home", "time_sec": 12.5, "detail": "CLAIM"},
        {"code": "SHOT", "team": "home", "time_sec": 50.0},
        {"code": "SAVE", "team": "home", "time_sec": 51.0},
    ]
    assert count_saves(events, team="home") == 1


def test_ppda_open_play_tackles_and_won_duels_only():
    team = [
        {"code": "TACKLE", "team": "home", "x": 70.0, "y": 30.0},
        {"code": "INTERCEPT", "team": "home", "x": 80.0, "y": 30.0},
        {"code": "FOUL", "team": "home", "x": 65.0, "y": 30.0},
        {"code": "DUEL", "team": "home", "x": 72.0, "y": 30.0, "outcome": "won"},
        {"code": "DUEL", "team": "home", "x": 74.0, "y": 30.0, "outcome": "lost"},
        {"code": "TACKLE", "team": "home", "x": 20.0, "y": 30.0},
    ]
    opp = [
        {"code": "PASS", "team": "away", "x": 30.0, "y": 30.0},
        {"code": "CROSS", "team": "away", "x": 40.0, "y": 10.0},
        {"code": "THROW", "team": "away", "x": 20.0, "y": 0.0},
        {"code": "FK", "team": "away", "x": 25.0, "y": 20.0},
        {"code": "CORNER", "team": "away", "x": 10.0, "y": 0.0},
        {"code": "PASS", "team": "away", "x": 80.0, "y": 30.0},
    ]
    # 2 open-play opponent passes in own 60% / 4 defensive actions.
    assert ppda_from_events(team, opp, pitch="percent") == 0.5


def test_free_kick_30m_checks_distance():
    assert free_kick_inside_30m(90.0, 34.0, pitch="metres")
    assert not free_kick_inside_30m(50.0, 34.0, pitch="metres")
    assert not free_kick_inside_30m(None, None)


def test_autotag_stats_use_shared_definitions():
    events = [
        {"code": "PASS", "team": "home", "confirmed": True, "time_sec": 1.0, "outcome": "OK", "x1": 70, "y1": 50, "x2": 90, "y2": 50},
        {"code": "CROSS", "team": "home", "confirmed": True, "time_sec": 4.0, "outcome": "FAIL", "x1": 80, "y1": 10, "x2": 92, "y2": 40},
        {"code": "THROW", "team": "home", "confirmed": True, "time_sec": 6.0, "outcome": "OK", "x1": 50, "y1": 0, "x2": 60, "y2": 10},
        {"code": "FK", "team": "home", "confirmed": True, "time_sec": 8.0, "x": 88, "y": 50, "detail": "FREE KICK"},
        {"code": "FK", "team": "home", "confirmed": True, "time_sec": 10.0, "x": 40, "y": 50, "detail": "FREE KICK"},
        {"code": "SHOT", "team": "home", "confirmed": True, "time_sec": 12.0, "detail": "GOAL", "x": 92, "y": 50},
        {"code": "SHOT", "team": "away", "confirmed": True, "detail": "ON", "x": 10, "y": 50, "time_sec": 20.0},
        {"code": "SAVE", "team": "home", "confirmed": True, "time_sec": 22.0},
        {"code": "SAVE", "team": "home", "confirmed": True, "time_sec": 80.0},
        {"code": "PASS", "team": "away", "confirmed": True, "time_sec": 24.0, "outcome": "OK", "x1": 20, "y1": 40, "x2": 30, "y2": 40},
        {"code": "TACKLE", "team": "home", "confirmed": True, "time_sec": 26.0, "x": 70, "y": 40},
        {"code": "DUEL", "team": "home", "confirmed": True, "time_sec": 28.0, "x": 75, "y": 40, "outcome": "won"},
        {"code": "DUEL", "team": "home", "confirmed": True, "time_sec": 30.0, "x": 76, "y": 40, "outcome": "lost"},
    ]
    stats = team_stats(events, "home", pitch="percent")
    assert stats["passes_attempted"] == 2
    assert stats["passes_completed"] == 1
    assert stats["pass_accuracy"] == 50.0
    assert stats["progressive_passes_attempted"] >= 1
    assert stats["shots"] == 1
    assert stats["shots_on_target"] == 1
    assert stats["xg"] > 0.0
    assert stats["saves"] == 1
    assert stats["free_kicks"] == 2
    assert stats["free_kicks_30m"] == 1
    assert stats["ppda"] is not None
    assert stats["possession_pct"] is not None


def test_published_autotag_stats_require_confirmation():
    events = [
        {"code": "PASS", "team": "home", "confirmed": True, "outcome": "OK", "time_sec": 1.0, "x1": 40, "y1": 40, "x2": 50, "y2": 40},
        {"code": "PASS", "team": "home", "confirmed": False, "outcome": "OK", "time_sec": 3.0, "x1": 50, "y1": 40, "x2": 60, "y2": 40},
        {"code": "PASS", "team": "away", "review_status": "confirmed", "outcome": "OK", "time_sec": 5.0, "x1": 20, "y1": 40, "x2": 30, "y2": 40},
    ]
    published = team_stats(events, "home", pitch="percent")
    assert published["passes_attempted"] == 1
    review = team_stats(events, "home", pitch="percent", review_mode=True)
    assert review["passes_attempted"] == 2


def test_video_engine_counts_shared_passes_and_goal_shots():
    stats = stats_from_video_events(
        job_id="def",
        probe={"filename": "clip.mp4", "duration_sec": 120, "width": 1280, "height": 720, "fps": 25},
        events=[
            {"time_sec": 1, "label": "Pass"},
            {"time_sec": 2, "label": "Cross"},
            {"time_sec": 3, "label": "Throw In"},
            {"time_sec": 4, "label": "Free Kick"},
            {"time_sec": 5, "label": "Shot", "detail": "GOAL"},
            {"time_sec": 6, "label": "Goal"},
        ],
    )
    assert stats["totals"]["passes"] == 2
    assert stats["totals"]["shots"] == 2
    assert stats["totals"]["shots_on_target"] == 2
    assert "shared" in stats["definitions"]["passes"].lower() or "Open-play" in stats["definitions"]["passes"]
    assert "ball-in-play" in stats["definitions"]["possession_pct"]
    assert "teams" not in stats


def test_video_engine_possession_uses_shared_ball_in_play_time():
    stats = stats_from_video_events(
        job_id="poss",
        probe={"filename": "clip.mp4", "duration_sec": 120, "width": 1280, "height": 720, "fps": 25},
        events=[
            {"time_sec": 1, "label": "Pass", "team": "home"},
            {"time_sec": 5, "label": "Drive", "team": "home"},
            {"time_sec": 8, "label": "Shot", "team": "away"},
            {"time_sec": 9, "label": "Out", "team": "away"},
            {"time_sec": 30, "label": "Pass", "team": "away"},
        ],
    )
    by_team = {row["team"]: row["possession_pct"] for row in stats["teams"]}
    # 4s home + 3s home. The Out stoppage and the later gap are excluded.
    assert by_team["home"] == 100.0
    assert by_team["away"] == 0.0


def test_video_per_90_uses_5400_over_duration_seconds():
    stats = stats_from_video_events(
        job_id="per90",
        probe={"filename": "match.mp4", "duration_sec": 5400, "width": 1280, "height": 720, "fps": 25},
        events=[
            {"time_sec": 10, "label": "Shot"},
            {"time_sec": 20, "label": "Shot"},
            {"time_sec": 30, "label": "Pass"},
        ],
    )
    # A 90-minute match must report the raw count, not 90/5400 of it.
    assert stats["per_90"]["shots"] == 2.0
    assert stats["per_90"]["passes"] == 1.0
