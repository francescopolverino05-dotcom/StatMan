"""Phase 5b clip-accuracy fixes. Offline only: no live model or OpenRouter calls."""

from __future__ import annotations

import inspect
from pathlib import Path
from unittest.mock import patch

from statman.autotag.budget import COMPLETION_USD_PER_TOKEN, PROMPT_USD_PER_TOKEN
from statman.autotag.clips import Clip, encode_for_model
from statman.autotag.pipeline import process_clip_results, run_clip_pipeline
from statman.autotag.stats import team_stats
from statman.autotag.tagger import (
    DEFAULT_TAGGER_MODEL,
    VisionLLMTagger,
    clip_context_text,
    core_prompt,
)
from statman.exporters.oncesport_xml import export_oncesport_xml


ROOT = Path(__file__).resolve().parents[1]
VIDEO = "/matches/napoli-palermo/H1_000.mp4"


class MockClipTagger:
    name = "mock"

    def __init__(self, clips: dict[int, list[dict]]):
        self._clips = clips

    def enabled(self) -> bool:
        return True

    def tag_clip(self, clip: Clip, context: dict) -> list[dict]:
        return [dict(event) for event in self._clips.get(clip.index, [])]


def test_default_tagger_model_is_gemini_3_flash_preview(monkeypatch):
    monkeypatch.delenv("TAGGER_MODEL", raising=False)
    tagger = VisionLLMTagger(api_url="https://example.invalid")
    assert tagger.model == "google/gemini-3-flash-preview"
    assert DEFAULT_TAGGER_MODEL == "google/gemini-3-flash-preview"
    source = (ROOT / "statman" / "autotag" / "tagger.py").read_text()
    assert "google/gemini-2.5-flash" not in source
    budget = (ROOT / "statman" / "autotag" / "budget.py").read_text()
    assert "google/gemini-3-flash-preview" in budget
    assert PROMPT_USD_PER_TOKEN == 0.50e-6
    assert COMPLETION_USD_PER_TOKEN == 3.00e-6

    monkeypatch.setenv("TAGGER_MODEL", "custom/override-model")
    overridden = VisionLLMTagger(api_url="https://example.invalid")
    assert overridden.model == "custom/override-model"


def test_video_sampling_config_is_at_least_2fps_without_480p_downscale(monkeypatch):
    monkeypatch.delenv("TAGGER_VIDEO_FPS", raising=False)
    monkeypatch.delenv("TAGGER_VIDEO_HEIGHT", raising=False)
    monkeypatch.delenv("TAGGER_VIDEO_STRETCH", raising=False)
    tagger = VisionLLMTagger(api_url="", model="")
    config = tagger.video_sampling_config()
    assert config["input_mode"] == "video"
    assert config["fps"] >= 2.0
    assert config["height"] is None
    assert config["original_resolution"] is True
    assert config["downscale_480p"] is False
    assert config["stretch"] is True
    assert config["frames_per_30s"] >= 60
    assert tagger.time_scale >= 2.0

    encode_src = inspect.getsource(encode_for_model)
    assert "scale=-2:480" not in encode_src
    assert "height: int = 480" not in encode_src
    tagger_src = (ROOT / "statman" / "autotag" / "tagger.py").read_text()
    assert 'TAGGER_VIDEO_HEIGHT") or 480' not in tagger_src
    requests_src = inspect.getsource(VisionLLMTagger._requests)
    assert "height=self.video_height" in requests_src
    assert "fps=self.video_fps" in requests_src
    assert "480" not in requests_src


def test_kit_and_direction_context_appears_in_rendered_tagger_prompt():
    clip = Clip(0, 0.0, 30.0, 0.0, 1, path="H1_000.mp4")
    context = {
        "teams": {"home": "Napoli", "away": "Palermo"},
        "home_kit": "sky blue",
        "away_kit": "pink and black",
        "home_attacks": "right",
        "period": 1,
    }
    rendered = clip_context_text(clip, context, scale=2.0)
    assert "sky blue" in rendered
    assert "pink and black" in rendered
    assert "Napoli" in rendered
    assert "Palermo" in rendered
    assert "RIGHT" in rendered
    assert "LEFT" in rendered
    assert "period 1" in rendered
    assert "shirt/kit colour" in rendered
    assert "never log both teams attacking the same goal" in rendered.lower()
    assert "x=91.67" in core_prompt()

    tagger = VisionLLMTagger(api_url="", model="", prompt="core")
    body = tagger.build_video_request(b"fake-mp4", context, clip)
    user_text = body["messages"][1]["content"][0]["text"]
    system_text = body["messages"][0]["content"]
    assert "sky blue" in user_text
    assert "pink and black" in user_text
    assert "home attacks the goal on the RIGHT" in user_text
    assert "kit colour" in system_text.lower() or "kit colours" in system_text.lower()


def test_team_stats_queried_by_club_name_match_home_away_events():
    events = [
        {
            "code": "PASS",
            "team": "home",
            "confirmed": True,
            "time_sec": 4.0,
            "outcome": "OK",
            "x1": 40.0,
            "y1": 30.0,
            "x2": 55.0,
            "y2": 32.0,
        },
        {
            "code": "SHOT",
            "team": "home",
            "confirmed": True,
            "time_sec": 12.0,
            "detail": "ON",
            "x": 88.0,
            "y": 34.0,
        },
        {
            "code": "PASS",
            "team": "away",
            "confirmed": True,
            "time_sec": 18.0,
            "outcome": "OK",
            "x1": 60.0,
            "y1": 40.0,
            "x2": 48.0,
            "y2": 38.0,
        },
        {
            "code": "PASS",
            "team": "away",
            "confirmed": True,
            "time_sec": 22.0,
            "outcome": "FAIL",
            "x1": 48.0,
            "y1": 38.0,
            "x2": 30.0,
            "y2": 20.0,
        },
    ]
    napoli = team_stats(
        events, team="Napoli", home_team="Napoli", away_team="Palermo", pitch="percent"
    )
    palermo = team_stats(
        events, team="palermo", home_team="Napoli", away_team="Palermo", pitch="percent"
    )
    home = team_stats(events, team="home", home_team="Napoli", away_team="Palermo", pitch="percent")
    away = team_stats(events, team="away", home_team="Napoli", away_team="Palermo", pitch="percent")
    assert napoli["passes_attempted"] == home["passes_attempted"] == 1
    assert napoli["shots"] == home["shots"] == 1
    assert palermo["passes_attempted"] == away["passes_attempted"] == 2
    assert palermo["shots"] == 0
    assert napoli["passes_attempted"] > 0
    assert palermo["passes_attempted"] > 0


def test_xml_action_name_uses_actual_team_names():
    events = [
        {"code": "SHOT", "team": "home", "confirmed": True, "time_sec": 9.0, "detail": "ON", "x": 90.0, "y": 34.0},
        {"code": "PASS", "team": "away", "confirmed": True, "time_sec": 14.0, "outcome": "OK", "x": 40.0, "y": 30.0},
    ]
    xml = export_oncesport_xml(
        events, video_path=VIDEO, home_team="Napoli", away_team="Palermo"
    )
    assert "Napoli / Tiri" in xml
    assert "Palermo / Passaggi" in xml
    assert "home / Tiri" not in xml
    assert "away / Passaggi" not in xml


def test_pipeline_maps_club_names_and_can_return_xml_pair():
    clips = [Clip(0, 0.0, 30.0, 0.0, 1, path="H1_000.mp4")]
    tagger = MockClipTagger(
        {
            0: [
                {
                    "code": "SHOT",
                    "team": "home",
                    "t_clip_seconds": 8.0,
                    "detail": "ON",
                    "x": 91.0,
                    "y": 34.0,
                    "confirmed": True,
                },
                {
                    "code": "PASS",
                    "team": "away",
                    "t_clip_seconds": 16.0,
                    "outcome": "OK",
                    "x": 42.0,
                    "y": 28.0,
                    "confirmed": True,
                },
            ]
        }
    )
    with patch("httpx.Client.post", side_effect=AssertionError("live model call")):
        result = run_clip_pipeline(
            clips,
            tagger,
            {
                "teams": {"home": "Napoli", "away": "Palermo"},
                "home_kit": "sky blue",
                "away_kit": "pink and black",
                "home_attacks": "left",
                "period": 1,
            },
            team="Napoli",
            video_path=VIDEO,
            home_team="Napoli",
            away_team="Palermo",
            export_pair=True,
        )
    assert result["stats"]["shots"] == 1
    assert result["stats"]["passes_attempted"] == 0
    pair = result["xml_pair"]
    assert "Napoli / Tiri" in pair["home"]
    assert "Palermo / Passaggi" in pair["away"]
    processed = process_clip_results(
        result["clip_results"],
        team="Palermo",
        video_path=VIDEO,
        home_team="Napoli",
        away_team="Palermo",
        export_pair=True,
    )
    assert processed["stats"]["passes_attempted"] == 1
