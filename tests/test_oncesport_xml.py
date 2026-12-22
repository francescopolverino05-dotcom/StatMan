"""Phase 3 Once Sport XML exporter."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from fastapi.testclient import TestClient

from statman.api import app
from statman.dedupe import clean_events
from statman.exporters.oncesport_xml import (
    export_oncesport_pair,
    export_oncesport_xml,
    parse_xml_time,
    write_oncesport_xml,
)

VIDEO = "/matches/home-away/full.mp4"


def _actions(xml: str) -> list[ET.Element]:
    root = ET.fromstring(xml)
    assert root.tag == "analysis"
    return list(root.findall("./actions/action"))


def _buttons(xml: str) -> list[str]:
    names = []
    for action in _actions(xml):
        label = action.get("actionName") or ""
        names.append(label.split(" / ")[-1])
    return names


def _pass(**kwargs):
    event = {
        "code": "PASS",
        "team": "home",
        "confirmed": True,
        "outcome": "OK",
        "player": "Rossi",
        "shirt": 8,
    }
    event.update(kwargs)
    return event


def test_export_writes_valid_once_sport_xml():
    xml = export_oncesport_xml(
        [_pass(time_sec=12.0, x1=40.0, y1=30.0, x2=55.0, y2=32.0)],
        video_path=VIDEO,
        home_team="Home",
        away_team="Away",
    )
    root = ET.fromstring(xml)
    assert root.tag == "analysis"
    assert root.find("actions") is not None
    actions = _actions(xml)
    assert len(actions) == 1
    action = actions[0]
    assert action.get("actionName", "").endswith("/ Passaggi")
    assert action.get("actionType") in {"Attacking", "Defending", "Other"}
    assert action.get("isGood") == "True"
    assert action.get("isBad") == "False"
    start = parse_xml_time(action.get("startTime"))
    end = parse_xml_time(action.get("endTime"))
    assert start >= 0
    assert end > start


def test_clean_events_runs_before_xml_write():
    events = [
        _pass(clip_ids=[0], time_sec=55.0, x=40.0, y=30.0, x2=50.0, y2=30.0),
        _pass(clip_ids=[1], time_sec=59.5, x=40.0, y=30.0, x2=50.0, y2=30.0),
    ]
    cleaned, report = clean_events(events, clip_overlap_seconds=5.0)
    assert report["overlap"] == 1
    assert len(cleaned) == 1
    xml = export_oncesport_xml(events, video_path=VIDEO, clip_overlap_seconds=5.0)
    assert _buttons(xml).count("Passaggi") == 1
    source = Path(__file__).resolve().parents[1] / "statman" / "exporters" / "oncesport_xml.py"
    text = source.read_text()
    export_fn = text.split("def export_oncesport_xml", 1)[1].split("def export_oncesport_pair", 1)[0]
    assert "clean_events(" in export_fn
    assert export_fn.index("clean_events(") < export_fn.index("_build_analysis(")


def test_standalone_card_does_not_invent_falli():
    events = [
        {
            "code": "CARD",
            "team": "away",
            "time_sec": 120.0,
            "detail": "YELLOW",
            "player": "Bianchi",
            "shirt": 4,
        }
    ]
    xml = export_oncesport_xml(events, video_path=VIDEO)
    buttons = _buttons(xml)
    assert "Falli" not in buttons
    assert "Cartellino" in buttons
    remarks = " ".join(action.get("remark") or "" for action in _actions(xml))
    assert "yellow card" in remarks


def test_card_attaches_to_existing_foul_without_second_falli():
    events = [
        {"code": "FOUL", "team": "home", "time_sec": 40.0, "player": "Verdi", "shirt": 6},
        {"code": "CARD", "team": "home", "time_sec": 70.0, "detail": "YELLOW", "shirt": 6},
    ]
    xml = export_oncesport_xml(events, video_path=VIDEO)
    buttons = _buttons(xml)
    assert buttons.count("Falli") == 1
    assert "Cartellino" not in buttons
    foul = next(action for action in _actions(xml) if (action.get("actionName") or "").endswith("/ Falli"))
    assert "yellow card" in (foul.get("remark") or "")


def test_home_and_away_interceptions_and_offsides_are_symmetric():
    events = [
        {"code": "INTERCEPT", "team": "home", "time_sec": 15.0, "x": 60.0, "y": 20.0},
        {"code": "INTERCEPT", "team": "away", "time_sec": 25.0, "x": 40.0, "y": 22.0},
        {"code": "OFFSIDE", "team": "home", "time_sec": 35.0, "x": 80.0, "y": 30.0},
        {"code": "OFFSIDE", "team": "away", "time_sec": 45.0, "x": 20.0, "y": 30.0},
    ]
    pair = export_oncesport_pair(events, video_path=VIDEO)
    home_buttons = _buttons(pair["home"])
    away_buttons = _buttons(pair["away"])
    assert home_buttons.count("Palle intercettate") == 1
    assert away_buttons.count("Palle intercettate") == 1
    assert home_buttons.count("Fuori gioco") == 1
    assert away_buttons.count("Fuori gioco") == 1
    assert "Palle perse" not in away_buttons
    combined = export_oncesport_xml(events, video_path=VIDEO)
    assert _buttons(combined).count("Palle intercettate") == 2
    assert _buttons(combined).count("Fuori gioco") == 2


def test_logged_duels_are_not_emitted_twice():
    one_side = [
        {"code": "DUEL", "team": "home", "time_sec": 18.0, "x": 55.0, "y": 30.0, "outcome": "won"},
    ]
    xml = export_oncesport_xml(one_side, video_path=VIDEO)
    duel_buttons = [name for name in _buttons(xml) if name.startswith("Duelli")]
    assert len(duel_buttons) == 1

    both_sides = [
        {"code": "DUEL", "team": "home", "time_sec": 18.0, "x": 55.0, "y": 30.0, "outcome": "won"},
        {"code": "DUEL", "team": "away", "time_sec": 18.4, "x": 55.0, "y": 30.0, "outcome": "lost"},
    ]
    combined = export_oncesport_xml(both_sides, video_path=VIDEO)
    duel_buttons = [name for name in _buttons(combined) if name.startswith("Duelli")]
    # Two logged sides stay two actions. The exporter does not synthesize extras.
    assert len(duel_buttons) == 2
    pair = export_oncesport_pair(both_sides, video_path=VIDEO)
    assert len([name for name in _buttons(pair["home"]) if name.startswith("Duelli")]) == 1
    assert len([name for name in _buttons(pair["away"]) if name.startswith("Duelli")]) == 1


def test_goal_shot_is_marked_is_good():
    events = [
        {
            "code": "SHOT",
            "team": "home",
            "time_sec": 50.0,
            "detail": "GOAL",
            "x": 92.0,
            "y": 34.0,
            "player": "Rossi",
            "shirt": 9,
        }
    ]
    xml = export_oncesport_xml(events, video_path=VIDEO, pitch="metres")
    shots = [action for action in _actions(xml) if (action.get("actionName") or "").endswith("/ Tiri")]
    assert len(shots) == 1
    assert shots[0].get("isGood") == "True"
    assert shots[0].get("isBad") == "False"
    assert "xG " in (shots[0].get("remark") or "")
    assert "GOAL" in (shots[0].get("remark") or "")


def test_progressive_pass_remark_uses_shared_definition():
    events = [
        _pass(time_sec=8.0, x1=70.0, y1=34.0, x2=90.0, y2=34.0),
    ]
    xml = export_oncesport_xml(events, video_path=VIDEO, pitch="metres")
    action = _actions(xml)[0]
    assert "progressive" in (action.get("remark") or "")


def test_clip_padding_clamps_start_and_keeps_end_after_start():
    events = [
        {"code": "SHOT", "team": "home", "time_sec": 2.0, "detail": "ON", "x": 90.0, "y": 34.0},
        {"code": "CORNER", "team": "away", "time_sec": 1.0, "x": 0.0, "y": 0.0},
        {"code": "FK", "team": "home", "time_sec": 0.5, "x": 80.0, "y": 30.0},
    ]
    xml = export_oncesport_xml(events, video_path=VIDEO)
    for action in _actions(xml):
        start = parse_xml_time(action.get("startTime"))
        end = parse_xml_time(action.get("endTime"))
        assert start >= 0
        assert end > start
    shot = next(action for action in _actions(xml) if (action.get("actionName") or "").endswith("/ Tiri"))
    # Shot padding is 6 s before the event; t=2 must clamp to 0.
    assert parse_xml_time(shot.get("startTime")) == 0.0
    assert parse_xml_time(shot.get("endTime")) > parse_xml_time(shot.get("startTime"))


def test_video_path_is_referenced_and_not_copied(tmp_path):
    video = tmp_path / "match.mp4"
    video.write_bytes(b"fake-video")
    xml_path = tmp_path / "out.xml"
    write_oncesport_xml(
        [_pass(time_sec=10.0, x=40.0, y=30.0)],
        xml_path,
        video_path=str(video),
    )
    xml = xml_path.read_text(encoding="utf-8")
    root = ET.fromstring(xml)
    assert root.get("videoFilepath") == str(video)
    assert _actions(xml)[0].get("videoFilepath") == str(video)
    copies = [path for path in tmp_path.iterdir() if path.suffix == ".mp4"]
    assert copies == [video]
    assert video.read_bytes() == b"fake-video"


def test_fail_and_blocked_shots_are_marked_is_bad():
    events = [
        _pass(time_sec=5.0, outcome="FAIL", x=40.0, y=30.0),
        {"code": "SHOT", "team": "home", "time_sec": 12.0, "detail": "OFF", "x": 88.0, "y": 30.0},
        {"code": "SHOT", "team": "away", "time_sec": 20.0, "detail": "BLOCKED", "x": 12.0, "y": 30.0},
    ]
    xml = export_oncesport_xml(events, video_path=VIDEO)
    flags = {
        (action.get("actionName") or "").split(" / ")[-1] + str(action.get("startTime")): (
            action.get("isGood"),
            action.get("isBad"),
        )
        for action in _actions(xml)
    }
    assert ("False", "True") in flags.values()
    bad_actions = [action for action in _actions(xml) if action.get("isBad") == "True"]
    assert len(bad_actions) == 3


def test_export_endpoint_returns_xml_pair():
    client = TestClient(app)
    response = client.post(
        "/api/export/oncesport",
        json={
            "events": [
                _pass(time_sec=9.0, x=40.0, y=30.0),
                {"code": "INTERCEPT", "team": "away", "time_sec": 14.0, "x": 33.0, "y": 20.0},
            ],
            "video_path": VIDEO,
            "home_team": "Home",
            "away_team": "Away",
        },
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["video_path"] == VIDEO
    home = ET.fromstring(payload["home"])
    away = ET.fromstring(payload["away"])
    assert home.get("videoFilepath") == VIDEO
    assert away.get("videoFilepath") == VIDEO
    assert "Palle intercettate" in payload["away"]
    assert payload["helper"] == "export_oncesport_xml"
