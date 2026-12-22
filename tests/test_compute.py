"""Offline unit tests for derived StatMan metrics."""

from __future__ import annotations

import pandas as pd

from statman.compute import (
    FIELD_LENGTH,
    PPDA_OWN_ZONE_X,
    _possession_pct,
    _ppda,
    _progressive_passes,
    _ratio,
    _sum_xg,
    _aerials,
)
from statman.definitions import is_progressive_pass


def test_progressive_pass_by_advance():
    passes = pd.DataFrame(
        [
            {
                "start_x": 70.0,
                "start_y": 34.0,
                "end_x": 90.0,
                "end_y": 34.0,
                "result_name": "success",
                "type_name": "pass",
            },
            {
                "start_x": 70.0,
                "start_y": 34.0,
                "end_x": 78.0,
                "end_y": 34.0,
                "result_name": "success",
                "type_name": "pass",
            },
            {
                "start_x": 70.0,
                "start_y": 34.0,
                "end_x": 95.0,
                "end_y": 34.0,
                "result_name": "success",
                "type_name": "throw_in",
            },
            {
                "start_x": 70.0,
                "start_y": 34.0,
                "end_x": 95.0,
                "end_y": 34.0,
                "result_name": "fail",
                "type_name": "pass",
            },
        ]
    )
    out = _progressive_passes(passes)
    assert len(out) == 1
    assert float(out.iloc[0]["end_x"]) == 90.0
    assert is_progressive_pass(70.0, 34.0, 90.0, 34.0, pitch="metres")


def test_progressive_pass_into_box():
    passes = pd.DataFrame(
        [
            {
                "start_x": 80.0,
                "start_y": 34.0,
                "end_x": 95.0,
                "end_y": 34.0,
                "result_name": "success",
                "type_name": "pass",
            },
        ]
    )
    assert len(_progressive_passes(passes)) == 1


def test_ppda():
    team = pd.DataFrame(
        [
            {"type_name": "tackle", "start_x": 70.0},
            {"type_name": "interception", "start_x": 80.0},
            {"type_name": "foul", "start_x": 10.0},  # own half — ignored
        ]
    )
    opp = pd.DataFrame(
        [
            {"type_name": "pass", "start_x": 20.0},
            {"type_name": "pass", "start_x": 40.0},
            {"type_name": "pass", "start_x": 90.0},  # advanced — ignored
            {"type_name": "cross", "start_x": PPDA_OWN_ZONE_X - 1},
            {"type_name": "throw_in", "start_x": 20.0},  # restart — ignored
            {"type_name": "freekick_short", "start_x": 30.0},
        ]
    )
    # 3 opponent open-play passes in own 60% / 2 defensive actions
    assert _ppda(team, opp) == 1.5


def test_xg_from_extra():
    events = pd.DataFrame(
        [
            {
                "type_name": "Shot",
                "extra": {"shot": {"statsbomb_xg": 0.25}},
            },
            {
                "type_name": "Shot",
                "extra": {"shot": {"statsbomb_xg": 0.1}},
            },
            {"type_name": "Pass", "extra": {}},
        ]
    )
    assert _sum_xg(events) == 0.35


def test_missing_xg_uses_fallback_not_zero():
    events = pd.DataFrame(
        [
            {"type_name": "Shot", "location": [110, 40], "extra": {"shot": {}}},
        ]
    )
    value = _sum_xg(events)
    assert value > 0.0
    assert value != 0.0


def test_aerials_lost_and_won():
    events = pd.DataFrame(
        [
            {
                "type_name": "Duel",
                "extra": {"duel": {"type": {"id": 10, "name": "Aerial Lost"}}},
            },
            {
                "type_name": "Pass",
                "extra": {"pass": {"aerial_won": True}},
            },
            {
                "type_name": "Duel",
                "extra": {"duel": {"type": {"id": 11, "name": "Tackle"}, "outcome": {"name": "Won"}}},
            },
        ]
    )
    won, lost = _aerials(events)
    assert won == 1
    assert lost == 1


def test_ratio():
    assert _ratio(3, 4) == 75.0
    assert _ratio(0, 0) is None
    assert FIELD_LENGTH == 105.0


def test_possession_keeps_statsbomb_chain_duration():
    # Team 1 has more on-ball events, but team 2's chain lasts longer.
    events = pd.DataFrame(
        [
            {
                "type_name": "Pass",
                "team_id": 1,
                "team_name": "Home",
                "possession": 1,
                "possession_team_id": 1,
                "period_id": 1,
                "timestamp": pd.Timedelta(seconds=0),
                "index": 1,
            },
            {
                "type_name": "Carry",
                "team_id": 1,
                "team_name": "Home",
                "possession": 1,
                "possession_team_id": 1,
                "period_id": 1,
                "timestamp": pd.Timedelta(seconds=2),
                "index": 2,
            },
            {
                "type_name": "Shot",
                "team_id": 1,
                "team_name": "Home",
                "possession": 1,
                "possession_team_id": 1,
                "period_id": 1,
                "timestamp": pd.Timedelta(seconds=3),
                "index": 3,
            },
            {
                "type_name": "Pass",
                "team_id": 2,
                "team_name": "Away",
                "possession": 2,
                "possession_team_id": 2,
                "period_id": 1,
                "timestamp": pd.Timedelta(seconds=4),
                "index": 4,
            },
            {
                "type_name": "Pressure",
                "team_id": 2,
                "team_name": "Away",
                "possession": 2,
                "possession_team_id": 2,
                "period_id": 1,
                "timestamp": pd.Timedelta(seconds=40),
                "index": 5,
            },
        ]
    )
    # Chain 1 lasts 3s, chain 2 lasts 36s. Duration share, not event share.
    assert _possession_pct(events, 1) == 7.7
    assert _possession_pct(events, 2) == 92.3
