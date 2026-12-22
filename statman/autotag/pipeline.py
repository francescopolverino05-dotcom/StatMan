"""Mock-friendly clip tagging pipeline.

Per-clip tagger output is merged, then passed through
``statman.dedupe.clean_events`` before stats from ``statman.definitions``
(via ``team_stats``) and Once Sport XML export.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from statman.autotag.clips import Clip
from statman.autotag.merge import _flatten_clip_events
from statman.autotag.quality import check_clip, parse_clip_output, retag_worthwhile
from statman.autotag.stats import team_stats
from statman.dedupe import clean_events
from statman.exporters.oncesport_xml import export_oncesport_pair, export_oncesport_xml


def _map_clip_event(clip: Clip, event: Mapping[str, Any]) -> dict[str, Any]:
    mapped = dict(event)
    mapped.setdefault("clip_id", clip.index)
    mapped.setdefault("clip_ids", [clip.index])
    t_clip = mapped.get("t_clip_seconds")
    if t_clip is None:
        t_clip = mapped.get("t")
    if mapped.get("time_sec") is None and t_clip is not None:
        mapped["time_sec"] = round(float(clip.match_start) + float(t_clip), 3)
        mapped.setdefault("t_match_seconds", mapped["time_sec"])
    if mapped.get("x") is None and mapped.get("x1") is not None:
        mapped["x"] = mapped.get("x1")
        mapped["y"] = mapped.get("y1")
    return mapped


def tag_clips(
    clips: Sequence[Clip],
    tagger: Any,
    context: dict[str, Any] | None = None,
) -> list[tuple[Clip, list[dict[str, Any]]]]:
    """Tag each clip with ``tagger``. Quiet clips may return an empty list."""

    context = dict(context or {})
    results: list[tuple[Clip, list[dict[str, Any]]]] = []
    for clip in clips:
        raw_events = tagger.tag_clip(clip, context) or []
        events, error = parse_clip_output(raw_events if not isinstance(raw_events, (str, bytes, dict)) else raw_events)
        if events is None:
            qa = check_clip(None, clip.duration, error=error or "invalid tagger output")
            if retag_worthwhile(qa):
                raw_events = tagger.tag_clip(clip, {**context, "corrective": qa}) or []
                events, error = parse_clip_output(raw_events)
        mapped = [_map_clip_event(clip, event) for event in (events or [])]
        qa = check_clip(mapped, clip.duration, error=error, clip_start=clip.match_start)
        # Structural retries only. Low-pass or empty clips pass and are kept.
        if retag_worthwhile(qa):
            raw_events = tagger.tag_clip(clip, {**context, "corrective": qa}) or []
            events, error = parse_clip_output(raw_events)
            mapped = [_map_clip_event(clip, event) for event in (events or [])]
            qa = check_clip(mapped, clip.duration, error=error, clip_start=clip.match_start)
        for event in mapped:
            event["qa"] = "ok" if qa.get("passed") else "failed"
        results.append((clip, mapped))
    return results


def process_clip_results(
    clip_results: Sequence[Any],
    *,
    team: str,
    video_path: str,
    home_team: str = "Home",
    away_team: str = "Away",
    pitch: str | None = "percent",
    review_mode: bool = True,
    clip_overlap_seconds: float | None = None,
    export_pair: bool = False,
) -> dict[str, Any]:
    """Merge clip events, clean them, then compute stats and Once Sport XML."""

    merged = _flatten_clip_events(clip_results)
    cleaned, report = clean_events(merged, clip_overlap_seconds=clip_overlap_seconds)
    stats = team_stats(
        cleaned,
        team,
        review_mode=review_mode,
        pitch=pitch,
        home_team=home_team,
        away_team=away_team,
    )
    xml = export_oncesport_xml(
        cleaned,
        video_path=video_path,
        home_team=home_team,
        away_team=away_team,
        pitch=pitch,
        clip_overlap_seconds=clip_overlap_seconds,
    )
    result = {
        "merged": merged,
        "events": cleaned,
        "clean_report": report,
        "stats": stats,
        "xml": xml,
    }
    if export_pair:
        result["xml_pair"] = export_oncesport_pair(
            cleaned,
            video_path=video_path,
            home_team=home_team,
            away_team=away_team,
            pitch=pitch,
            clip_overlap_seconds=clip_overlap_seconds,
        )
    return result


def run_clip_pipeline(
    clips: Sequence[Clip],
    tagger: Any,
    context: dict[str, Any] | None = None,
    *,
    team: str,
    video_path: str,
    home_team: str = "Home",
    away_team: str = "Away",
    pitch: str | None = "percent",
    review_mode: bool = True,
    clip_overlap_seconds: float | None = None,
    export_pair: bool = False,
) -> dict[str, Any]:
    """Tag clips, merge, clean, then stats and Once Sport XML."""

    clip_results = tag_clips(clips, tagger, context)
    processed = process_clip_results(
        clip_results,
        team=team,
        video_path=video_path,
        home_team=home_team,
        away_team=away_team,
        pitch=pitch,
        review_mode=review_mode,
        clip_overlap_seconds=clip_overlap_seconds,
        export_pair=export_pair,
    )
    processed["clip_results"] = clip_results
    return processed
