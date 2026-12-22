"""Phase 2 event cleaner: overlap, same-clip, loops, stoppages, restarts, replay."""

from __future__ import annotations

from pathlib import Path

from statman.autotag.merge import build_timeline, clean_timeline, dedupe_events
from statman.autotag.stats import team_stats
from statman.dedupe import REMOVAL_REASONS, clean_events, clip_overlap_seconds, empty_report


ROOT = Path(__file__).resolve().parents[1]


def _pass(**kwargs):
    event = {"code": "PASS", "team": "home", "confirmed": True, "outcome": "OK"}
    event.update(kwargs)
    return event


def test_overlap_window_covers_clip_overlap_and_is_at_least_five_seconds():
    assert clip_overlap_seconds(None) >= 5.0
    assert clip_overlap_seconds(2.0) == 5.0
    assert clip_overlap_seconds(5.0) == 5.0
    assert clip_overlap_seconds(8.0) == 8.0
    source = (ROOT / "statman" / "dedupe.py").read_text()
    assert "DEDUPE_WINDOW_SECONDS" not in source
    assert "MIN_OVERLAP_WINDOW_SECONDS = 5.0" in source


def test_overlap_matches_four_point_five_second_drift_across_five_second_clip_overlap():
    events = [
        _pass(clip_ids=[0], time_sec=55.0, x=40.0, y=30.0, shirt=8),
        _pass(clip_ids=[1], time_sec=59.5, x=41.0, y=31.0, shirt=8),
    ]
    cleaned, report = clean_events(events, clip_overlap_seconds=5.0)
    assert len(cleaned) == 1
    assert report["overlap"] == 1
    assert cleaned[0]["clip_ids"] == [0, 1]


def test_overlap_matches_pass_and_cross_even_when_shirt_numbers_are_missing():
    events = [
        {"code": "PASS", "team": "home", "clip_id": 0, "time_sec": 20.0, "x": 70.0, "y": 20.0},
        {"code": "CROSS", "team": "home", "clip_id": 1, "time_sec": 21.2, "x": 72.0, "y": 18.0},
        {"code": "LONG", "team": "away", "clip_id": 0, "time_sec": 30.0, "x": 40.0, "y": 40.0},
        {"code": "THROUGH", "team": "away", "clip_id": 1, "time_sec": 33.0, "x": 41.0, "y": 42.0},
    ]
    cleaned, report = clean_events(events, clip_overlap_seconds=5.0)
    assert report["overlap"] == 2
    assert len(cleaned) == 2
    families = {(event["team"], event["code"]) for event in cleaned}
    assert ("home", "PASS") in families or ("home", "CROSS") in families
    assert ("away", "LONG") in families or ("away", "THROUGH") in families


def test_same_clip_repeat_removal_keeps_real_later_pass():
    events = [
        _pass(clip_ids=[3], time_sec=10.0, x=40.0, y=40.0, x2=50.0, y2=40.0, shirt=6),
        _pass(clip_ids=[3], time_sec=11.2, x=40.5, y=40.2, x2=50.2, y2=40.1, shirt=6),
        _pass(clip_ids=[3], time_sec=16.0, x=62.0, y=28.0, x2=74.0, y2=30.0, shirt=10),
    ]
    cleaned, report = clean_events(events)
    assert report["same-clip"] == 1
    assert len(cleaned) == 2
    assert [event["time_sec"] for event in cleaned] == [10.0, 16.0]


def test_generic_coordinate_loop_detection_without_hardcoded_clip_ids():
    events = [
        _pass(clip_id="alpha", time_sec=10.0, x=40.0, y=50.0, x2=55.0, y2=50.0),
        _pass(clip_id="alpha", time_sec=13.5, x=55.0, y=50.0, x2=40.0, y2=50.0),
        _pass(clip_id="alpha", time_sec=17.0, x=40.0, y=50.0, x2=55.0, y2=50.0),
        _pass(clip_id="alpha", time_sec=20.5, x=55.0, y=50.0, x2=40.0, y2=50.0),
        _pass(clip_id="beta", time_sec=30.0, x=20.0, y=20.0, x2=33.0, y2=22.0),
        _pass(clip_id="beta", time_sec=34.0, x=33.0, y=22.0, x2=48.0, y2=25.0),
    ]
    cleaned, report = clean_events(events)
    assert report["loop"] == 2
    kept_times = [event["time_sec"] for event in cleaned]
    assert kept_times == [10.0, 13.5, 30.0, 34.0]
    source = (ROOT / "statman" / "dedupe.py").read_text()
    assert "H1_15" not in source
    assert "H2_06" not in source


def test_stoppage_passes_stay_dropped_when_recovery_or_duel_appears_before_restart():
    events = [
        _pass(time_sec=1.0, x=40.0, y=40.0),
        {"code": "FOUL", "team": "away", "time_sec": 2.0, "x": 41.0, "y": 40.0},
        _pass(time_sec=3.0, x=41.0, y=40.0),
        {"code": "RECOVERY", "team": "home", "time_sec": 4.0, "x": 42.0, "y": 40.0},
        _pass(time_sec=5.0, x=43.0, y=41.0),
        {"code": "DUEL", "team": "away", "time_sec": 6.0, "x": 44.0, "y": 41.0, "outcome": "won"},
        _pass(time_sec=7.0, x=45.0, y=42.0),
        {"code": "FK", "team": "home", "time_sec": 8.0, "x": 45.0, "y": 42.0},
        _pass(time_sec=10.0, x=50.0, y=40.0),
    ]
    cleaned, report = clean_events(events)
    assert report["stoppage"] == 3
    codes = [event["code"] for event in cleaned]
    assert codes == ["PASS", "FOUL", "RECOVERY", "DUEL", "FK", "PASS"]
    assert [event["time_sec"] for event in cleaned if event["code"] == "PASS"] == [1.0, 10.0]


def test_restart_once_drops_duplicate_pass_beside_restart():
    events = [
        {"code": "THROW", "team": "home", "time_sec": 12.0, "x": 10.0, "y": 0.0},
        _pass(time_sec=12.0, x=10.0, y=0.0),
        _pass(time_sec=15.0, x=18.0, y=8.0),
        {"code": "CORNER", "team": "away", "time_sec": 40.0, "x": 100.0, "y": 0.0},
        {"code": "PASS", "team": "away", "time_sec": 40.0, "x": 100.0, "y": 1.0, "confirmed": True},
    ]
    cleaned, report = clean_events(events)
    assert report["restart-duplicate"] == 2
    assert [event["code"] for event in cleaned] == ["THROW", "PASS", "CORNER"]
    assert cleaned[1]["time_sec"] == 15.0


def test_replay_span_filtering_drops_events_inside_interval():
    events = [
        _pass(time_sec=1.0, x=30.0, y=30.0),
        {"code": "REPLAY", "time_sec": 2.0},
        _pass(time_sec=2.5, x=80.0, y=20.0),
        {"code": "SHOT", "team": "home", "time_sec": 3.0, "detail": "ON"},
        {"code": "REPLAY_END", "time_sec": 4.0},
        _pass(time_sec=5.0, x=35.0, y=32.0),
    ]
    cleaned, report = clean_events(events)
    assert report["replay"] == 4
    assert [event.get("code") for event in cleaned] == ["PASS", "PASS"]
    assert [event["time_sec"] for event in cleaned] == [1.0, 5.0]


def test_report_shape_lists_every_removal_reason():
    report = empty_report()
    for reason in ("overlap", "same-clip", "loop", "stoppage", "restart-duplicate", "replay"):
        assert reason in report
        assert reason in REMOVAL_REASONS
    cleaned, live = clean_events([_pass(time_sec=1.0, x=1.0, y=1.0)])
    assert set(REMOVAL_REASONS) <= set(live)
    assert live["kept"] == 1
    assert live["input"] == 1
    assert live["removed_total"] == 0
    assert cleaned[0]["code"] == "PASS"


def test_merge_and_stats_run_the_cleaner_before_counting():
    events = [
        _pass(clip_ids=[0], time_sec=55.0, x=40.0, y=30.0, x2=50.0, y2=30.0),
        _pass(clip_ids=[1], time_sec=59.5, x=40.0, y=30.0, x2=50.0, y2=30.0),
        {"code": "FOUL", "team": "away", "time_sec": 70.0, "confirmed": True},
        _pass(time_sec=71.0, x=44.0, y=30.0, x2=48.0, y2=30.0),
        {"code": "FK", "team": "home", "time_sec": 80.0, "confirmed": True, "x": 44.0, "y": 30.0},
    ]
    cleaned, report = clean_timeline(events, clip_overlap_seconds=5.0)
    assert report["overlap"] == 1
    assert report["stoppage"] == 1
    assert len(dedupe_events(events)) == len(cleaned)
    merged = build_timeline([(type("Clip", (), {"index": 0})(), events[:1]), (type("Clip", (), {"index": 1})(), events[1:])])
    assert len(merged) == 3
    stats = team_stats(events, "home", pitch="percent")
    assert stats["passes_attempted"] == 1


def test_requirements_keep_psycopg_binary_pin():
    text = (ROOT / "requirements.txt").read_text()
    assert "psycopg[binary]>=3.1,<4" in text
