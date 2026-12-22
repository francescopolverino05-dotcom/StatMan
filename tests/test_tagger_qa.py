"""Phase 4 tagger and QA cleanup. Offline only: no live model or OpenRouter calls."""

from __future__ import annotations

import inspect
from pathlib import Path
from unittest.mock import patch

from statman.autotag.clips import Clip, cut_command, encode_for_model, plan_clips
from statman.autotag.pipeline import run_clip_pipeline
from statman.autotag.quality import check_clip, parse_clip_output, retag_worthwhile, thresholds
from statman.autotag.tagger import (
    CORE_PROMPT,
    LIVE_BALL_RULES,
    VisionLLMTagger,
    analyst_prompt,
    core_prompt,
    _system_prompt,
)
from statman.dedupe import clean_events
from statman.definitions import is_pass
from statman.exporters.oncesport_xml import export_oncesport_xml


ROOT = Path(__file__).resolve().parents[1]
VIDEO = "/matches/home-away/full.mp4"


class MockClipTagger:
    """Deterministic per-clip tagger. Never opens HTTP."""

    name = "mock"

    def __init__(self, clips: dict[int, list[dict]]):
        self._clips = clips
        self.calls: list[int] = []

    def enabled(self) -> bool:
        return True

    def tag_clip(self, clip: Clip, context: dict) -> list[dict]:
        self.calls.append(clip.index)
        return [dict(event) for event in self._clips.get(clip.index, [])]


def test_default_clip_commands_keep_original_quality_without_480p_downscale():
    clip = Clip(0, 0.0, 12.0, 0.0, 1)
    cmd = cut_command(Path("match_1080p.mp4"), clip, Path("clip_00000.mp4"))
    joined = " ".join(cmd)
    assert "-c" in cmd and "copy" in cmd
    assert "scale=" not in joined
    assert "480" not in joined
    assert "libx264" not in joined
    assert "-vf" not in cmd

    source = (ROOT / "statman" / "autotag" / "clips.py").read_text()
    cut_fn = source.split("def cut_command", 1)[1].split("def cut_clip", 1)[0]
    assert "-c" in cut_fn and "copy" in cut_fn
    assert "480" not in cut_fn
    assert "scale=" not in cut_fn

    tagger = VisionLLMTagger(api_url="", model="")
    assert tagger.video_height is None
    assert tagger.video_fps is not None and tagger.video_fps >= 2.0
    assert tagger.video_stretch is True
    encode_src = inspect.getsource(encode_for_model)
    assert "height: int | None = None" in encode_src
    assert "scale=-2:480" not in encode_src
    assert "height: int = 480" not in encode_src
    tagger_src = (ROOT / "statman" / "autotag" / "tagger.py").read_text()
    assert 'TAGGER_VIDEO_HEIGHT") or 480' not in tagger_src
    assert "or 480)" not in tagger_src


def test_size_limit_shortens_clips_instead_of_downscaling():
    duration = 120.0
    source_bytes = 120 * 1_000_000  # 1 MB/s
    clips = plan_clips(duration, source_bytes=source_bytes, max_clip_bytes=20_000_000)
    assert clips
    assert all(clip.duration <= 20.5 for clip in clips)
    default = plan_clips(duration)
    assert default[0].duration == 60.0


def test_quiet_or_low_pass_clips_pass_qa_without_retries():
    empty = check_clip([], 60.0)
    assert empty["passed"] is True
    assert retag_worthwhile(empty) is False

    low = check_clip(
        [
            {"code": "PASS", "team": "home", "t_clip_seconds": 12.4, "outcome": "success"},
            {"code": "THROW", "team": "away", "t_clip_seconds": 40.0},
        ],
        60.0,
    )
    assert low["passed"] is True
    assert retag_worthwhile(low) is False
    assert "STATMAN_QA_MIN_PASSES" not in thresholds()
    assert "STATMAN_QA_MAX_SILENCE" not in thresholds()

    source = (ROOT / "statman" / "autotag" / "quality.py").read_text()
    assert "STATMAN_QA_MIN_PASSES" not in source
    assert "STATMAN_QA_MAX_SILENCE" not in source
    assert "too_few_passes" not in source
    assert "silent_stretch" not in source


def test_structural_qa_rejects_bad_format_codes_and_timestamps():
    events, error = parse_clip_output("not-json-or-log")
    assert events is None
    failed = check_clip(None, 60.0, error=error)
    assert failed["passed"] is False
    assert retag_worthwhile(failed) is True

    bad_code = check_clip([{"code": "NOT_A_CODE", "t_clip_seconds": 3.0}], 60.0)
    assert bad_code["passed"] is False
    assert any(issue["code"] == "invalid_code" for issue in bad_code["hard"])

    outside = check_clip([{"code": "PASS", "t_clip_seconds": 90.0}], 60.0)
    assert outside["passed"] is False
    assert any(issue["code"] == "clock_outside_clip" for issue in outside["hard"])

    log_events, log_error = parse_clip_output(
        "00:12|home|PASS|Rossi|8|1|40,50|55,50||0.9\n"
    )
    assert log_error is None
    assert log_events and log_events[0]["code"] == "PASS"
    assert check_clip(log_events, 60.0)["passed"] is True


def test_tagger_prompts_contain_no_minimum_event_quotas():
    prompts = [
        core_prompt(),
        analyst_prompt(),
        _system_prompt("base"),
        _system_prompt("v2"),
        "\n".join(CORE_PROMPT),
        "\n".join(LIVE_BALL_RULES),
    ]
    banned = (
        "30-55",
        "30–55",
        "every pass",
        "log every",
        "EVERY on-ball",
        "minimum number of passes",
        "min 12",
        "at least 12 passes",
        "never skip quiet",
        "STATMAN_QA_MIN_PASSES",
    )
    required = (
        "live-ball events during playing time",
        "Never tag replays or passes during stoppages",
        "Count each restart (throw-in, free kick, corner, goal kick) once",
        "Leave quiet or stoppage windows empty rather than guessing",
    )
    for prompt in prompts:
        lower = prompt.lower()
        for phrase in banned:
            assert phrase.lower() not in lower, phrase
        if prompt in {"\n".join(LIVE_BALL_RULES)} or "core" in prompt.lower() or "analyst" in prompt.lower() or prompt.startswith("You are"):
            for phrase in required:
                assert phrase in prompt


def test_mocked_multi_clip_run_flows_through_clean_events_stats_and_xml():
    clips = [
        Clip(0, 0.0, 60.0, 0.0, 1, path="clip0.mp4"),
        Clip(1, 55.0, 115.0, 55.0, 1, path="clip1.mp4"),
    ]
    tagger = MockClipTagger(
        {
            0: [
                {
                    "code": "PASS",
                    "team": "home",
                    "t_clip_seconds": 55.0,
                    "x": 40.0,
                    "y": 30.0,
                    "x2": 50.0,
                    "y2": 30.0,
                    "outcome": "OK",
                    "confirmed": True,
                    "shirt": 8,
                },
                {
                    "code": "PASS",
                    "team": "home",
                    "t_clip_seconds": 20.0,
                    "x": 35.0,
                    "y": 40.0,
                    "x2": 48.0,
                    "y2": 42.0,
                    "outcome": "OK",
                    "confirmed": True,
                    "shirt": 6,
                },
            ],
            1: [
                {
                    "code": "PASS",
                    "team": "home",
                    "t_clip_seconds": 4.5,
                    "x": 40.0,
                    "y": 30.0,
                    "x2": 50.0,
                    "y2": 30.0,
                    "outcome": "OK",
                    "confirmed": True,
                    "shirt": 8,
                },
                {
                    "code": "SHOT",
                    "team": "home",
                    "t_clip_seconds": 18.0,
                    "x": 92.0,
                    "y": 50.0,
                    "detail": "ON",
                    "confirmed": True,
                },
            ],
        }
    )

    with patch("httpx.Client.post", side_effect=AssertionError("live model call")):
        result = run_clip_pipeline(
            clips,
            tagger,
            {"teams": {"home": "Home", "away": "Away"}},
            team="home",
            video_path=VIDEO,
            home_team="Home",
            away_team="Away",
            clip_overlap_seconds=5.0,
        )

    assert tagger.calls == [0, 1]
    cleaned, report = clean_events(result["merged"], clip_overlap_seconds=5.0)
    assert report["overlap"] >= 1
    assert len(result["events"]) == len(cleaned)
    assert result["clean_report"]["kept"] == len(cleaned)
    assert result["stats"]["passes_attempted"] == sum(1 for event in cleaned if is_pass(event.get("code")))
    assert result["stats"]["shots"] == 1
    assert result["stats"]["definitions"]
    xml = result["xml"]
    assert xml.startswith("<?xml")
    assert "<analysis" in xml
    assert "Passaggi" in xml
    exported = export_oncesport_xml(result["events"], video_path=VIDEO, home_team="Home", away_team="Away")
    assert exported.count("Passaggi") == xml.count("Passaggi")

    pipeline_src = (ROOT / "statman" / "autotag" / "pipeline.py").read_text()
    process_fn = pipeline_src.split("def process_clip_results", 1)[1].split("def run_clip_pipeline", 1)[0]
    assert "clean_events(" in process_fn
    assert process_fn.index("clean_events(") < process_fn.index("team_stats(")
    assert process_fn.index("clean_events(") < process_fn.index("export_oncesport_xml(")
