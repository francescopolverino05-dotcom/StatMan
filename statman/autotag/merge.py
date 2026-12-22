"""Merge per-clip autotag events into one cleaned match timeline.

Cleaning is delegated to ``statman.dedupe`` so overlap duplicates, same-clip
repeats, coordinate loops, stoppage passes, restart duplicates, and replay
events are removed before stats or export consume the timeline.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from statman.dedupe import clean_events, clip_overlap_seconds

DEFAULT_CLIP_OVERLAP_SECONDS = 5.0


def _flatten_clip_events(
    clip_results: Sequence[Any] | Iterable[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for item in clip_results:
        if isinstance(item, Mapping):
            events.append(dict(item))
            continue
        if isinstance(item, tuple) and len(item) == 2:
            clip, raw_events = item
            clip_id = getattr(clip, "index", None)
            if clip_id is None and isinstance(clip, Mapping):
                clip_id = clip.get("index", clip.get("clip_id"))
            for raw in raw_events or []:
                event = dict(raw)
                if clip_id is not None and not event.get("clip_ids") and event.get("clip_id") is None:
                    event["clip_ids"] = [clip_id]
                events.append(event)
            continue
        if isinstance(item, Sequence) and not isinstance(item, (str, bytes)):
            events.extend(dict(event) for event in item)
    return events


def dedupe_events(
    events: Sequence[Mapping[str, Any]],
    *,
    clip_overlap_seconds: float | None = None,
) -> list[dict[str, Any]]:
    """Return the cleaned event list. See ``clean_timeline`` for the report."""
    cleaned, _report = clean_events(events, clip_overlap_seconds=clip_overlap_seconds)
    return cleaned


def clean_timeline(
    events: Sequence[Mapping[str, Any]],
    *,
    clip_overlap_seconds: float | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Clean a flat event list and return ``(events, report)``."""
    return clean_events(events, clip_overlap_seconds=clip_overlap_seconds)


def build_timeline(
    clip_results: Sequence[Any],
    *,
    clip_overlap_seconds: float | None = None,
) -> list[dict[str, Any]]:
    """Flatten clip outputs and return the cleaned match timeline."""
    cleaned, _report = clean_events(
        _flatten_clip_events(clip_results),
        clip_overlap_seconds=clip_overlap_seconds,
    )
    return cleaned


def merge_clip_events(
    clip_results: Sequence[Any],
    *,
    clip_overlap_seconds: float | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Flatten clip outputs, clean them, and return the structured report."""
    return clean_events(
        _flatten_clip_events(clip_results),
        clip_overlap_seconds=clip_overlap_seconds,
    )


__all__ = [
    "DEFAULT_CLIP_OVERLAP_SECONDS",
    "build_timeline",
    "clean_timeline",
    "clip_overlap_seconds",
    "dedupe_events",
    "merge_clip_events",
]
