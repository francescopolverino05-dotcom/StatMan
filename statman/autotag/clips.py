"""Plan and cut overlapping clips from a match video (ffmpeg).

A clip records both its video offset and its match-clock offset so tagger
times can be mapped back to the match clock. ``segments`` maps video time to
match time, e.g. a second half that starts at video 3120 s but match 2700 s::

    [{"video_start": 0, "match_start": 0}, {"video_start": 3120, "match_start": 2700}]

Clips are split with lossless stream copy (``ffmpeg -c copy``) so original
resolution and frame rate, including 1080p, are preserved. When a size limit
applies, clips are shortened instead of being downscaled.
"""

from __future__ import annotations

import math
import os
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DEFAULT_CLIP_SECONDS = 60.0
DEFAULT_OVERLAP_SECONDS = 5.0
MIN_CLIP_SECONDS = 5.0


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    try:
        value = float(raw) if raw else default
    except ValueError:
        return default
    return value if math.isfinite(value) else default


def env_clip_seconds() -> float:
    """Clip length: ``STATMAN_CLIP_SECONDS`` (default 60)."""
    value = _env_float("STATMAN_CLIP_SECONDS", DEFAULT_CLIP_SECONDS)
    return value if value > 0 else DEFAULT_CLIP_SECONDS


def env_overlap_seconds() -> float:
    """Overlap between consecutive clips: ``STATMAN_CLIP_OVERLAP`` (default 5)."""
    value = _env_float("STATMAN_CLIP_OVERLAP", DEFAULT_OVERLAP_SECONDS)
    if value < 0 or value >= env_clip_seconds():
        return min(DEFAULT_OVERLAP_SECONDS, env_clip_seconds() / 2)
    return value


def env_max_clip_bytes() -> int | None:
    """Optional size cap: ``STATMAN_CLIP_MAX_BYTES``. Unset means no cap."""
    raw = os.environ.get("STATMAN_CLIP_MAX_BYTES", "").strip()
    if not raw:
        return None
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if value > 0 else None


def configured_video_dir() -> Path | None:
    raw = os.environ.get("STATMAN_VIDEO_DIR", "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    path.mkdir(parents=True, exist_ok=True)
    return path


@dataclass(frozen=True)
class Clip:
    index: int
    video_start: float
    video_end: float
    match_start: float
    period: int
    path: str | None = None

    @property
    def duration(self) -> float:
        return round(self.video_end - self.video_start, 3)

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "duration": self.duration}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Clip":
        return cls(
            index=int(d["index"]),
            video_start=float(d["video_start"]),
            video_end=float(d["video_end"]),
            match_start=float(d["match_start"]),
            period=int(d.get("period") or 1),
            path=d.get("path"),
        )


def _norm_segments(segments: list[dict[str, Any]] | None) -> list[dict[str, float]]:
    segs = sorted(
        ({"video_start": float(s["video_start"]), "match_start": float(s["match_start"])} for s in (segments or [])),
        key=lambda s: s["video_start"],
    )
    if not segs or segs[0]["video_start"] > 0:
        segs.insert(0, {"video_start": 0.0, "match_start": 0.0} if not segs else {
            "video_start": 0.0, "match_start": segs[0]["match_start"] - segs[0]["video_start"]})
    return segs


def video_to_match(t_video: float, segments: list[dict[str, Any]] | None = None) -> tuple[float, int]:
    """Map a video timestamp to (match clock seconds, period index starting at 1)."""

    segs = _norm_segments(segments)
    period = 1
    seg = segs[0]
    for i, s in enumerate(segs):
        if t_video >= s["video_start"]:
            seg, period = s, i + 1
    return round(max(0.0, seg["match_start"] + (t_video - seg["video_start"])), 3), period


def clip_seconds_for_size(
    duration: float,
    source_bytes: int,
    max_bytes: int,
    *,
    clip_seconds: float | None = None,
    overlap_seconds: float | None = None,
) -> float:
    """Keep original quality: shorten clips when a byte cap would otherwise be exceeded."""

    length = clip_seconds if clip_seconds is not None else env_clip_seconds()
    overlap = overlap_seconds if overlap_seconds is not None else env_overlap_seconds()
    if duration <= 0 or source_bytes <= 0 or max_bytes <= 0:
        return length
    bytes_per_sec = source_bytes / duration
    if bytes_per_sec <= 0:
        return length
    max_seconds = max_bytes / bytes_per_sec
    floor = max(MIN_CLIP_SECONDS, overlap + 0.5)
    return max(floor, min(length, max_seconds))


def plan_clips(
    duration: float,
    *,
    clip_seconds: float | None = None,
    overlap_seconds: float | None = None,
    segments: list[dict[str, Any]] | None = None,
    source_bytes: int | None = None,
    max_clip_bytes: int | None = None,
) -> list[Clip]:
    """Overlapping windows covering [0, duration]. Last clip ends at duration.

    Clip length / overlap default to ``STATMAN_CLIP_SECONDS`` / ``STATMAN_CLIP_OVERLAP``.
    When ``max_clip_bytes`` (or ``STATMAN_CLIP_MAX_BYTES``) is set, clips are
    shortened so each stream-copied file stays under the cap.
    """

    if clip_seconds is None:
        clip_seconds = env_clip_seconds()
    if overlap_seconds is None:
        overlap_seconds = env_overlap_seconds()
    if max_clip_bytes is None:
        max_clip_bytes = env_max_clip_bytes()
    if max_clip_bytes and source_bytes:
        clip_seconds = clip_seconds_for_size(
            duration,
            int(source_bytes),
            int(max_clip_bytes),
            clip_seconds=clip_seconds,
            overlap_seconds=overlap_seconds,
        )
        if overlap_seconds >= clip_seconds:
            overlap_seconds = max(0.0, clip_seconds / 2)

    if duration <= 0:
        return []
    if clip_seconds <= 0 or overlap_seconds < 0 or overlap_seconds >= clip_seconds:
        raise ValueError("need clip_seconds > overlap_seconds >= 0")
    step = clip_seconds - overlap_seconds
    count = max(1, math.ceil(max(0.0, duration - overlap_seconds) / step))
    clips: list[Clip] = []
    for i in range(count):
        start = round(i * step, 3)
        end = round(min(duration, start + clip_seconds), 3)
        if end - start <= 0:
            break
        match_start, period = video_to_match(start, segments)
        clips.append(Clip(i, start, end, match_start, period))
    return clips


def clips_dir(match_id: str) -> Path:
    base = configured_video_dir()
    if base is None:
        base = Path(__file__).resolve().parent.parent.parent / ".data" / "autotag"
        base.mkdir(parents=True, exist_ok=True)
    path = base / "clips" / match_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def _ffmpeg_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}


def cut_command(src: Path, clip: Clip, dest: Path) -> list[str]:
    """Default split command: lossless stream copy, original resolution and fps."""

    return [
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{clip.video_start:.3f}", "-i", str(src),
        "-t", f"{clip.duration:.3f}",
        "-c", "copy",
        "-avoid_negative_ts", "make_zero",
        str(dest),
    ]


def cut_clip(src: Path, clip: Clip, out_dir: Path) -> Clip:
    out = out_dir / f"clip_{clip.index:05d}.mp4"
    if not (out.exists() and out.stat().st_size > 0):
        tmp = out.with_suffix(".part.mp4")
        cmd = cut_command(src, clip, tmp)
        subprocess.run(cmd, check=True, env=_ffmpeg_env(), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        tmp.replace(out)
    return Clip(clip.index, clip.video_start, clip.video_end, clip.match_start, clip.period, str(out))


def extract_frames(clip_path: Path, n_frames: int, duration: float, *, width: int | None = None) -> list[tuple[float, bytes]]:
    """Sample ``n_frames`` evenly spaced JPEG frames: [(t_clip_seconds, jpeg bytes)].

    Frames keep the source width unless ``width`` is set explicitly.
    """

    n = max(1, n_frames)
    frames: list[tuple[float, bytes]] = []
    for i in range(n):
        t = round(duration * (i + 0.5) / n, 3)
        cmd = [
            "ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(clip_path),
            "-frames:v", "1",
        ]
        if width:
            cmd += ["-vf", f"scale={int(width)}:-2"]
        cmd += ["-f", "image2", "-c:v", "mjpeg", "pipe:1"]
        proc = subprocess.run(cmd, check=True, env=_ffmpeg_env(), capture_output=True)
        if proc.stdout:
            frames.append((t, proc.stdout))
    return frames


def encode_for_model(
    clip_path: Path,
    *,
    height: int | None = None,
    bitrate: str | None = None,
    fps: float | None = None,
    stretch: bool = False,
    start: float | None = None,
    duration: float | None = None,
) -> bytes:
    """Return clip bytes for a video-capable model.

    With no height/bitrate/fps/stretch, the original file is returned: no
    resolution downscale. A sub-window is cut with stream copy. Re-encoding
    happens when a caller asks for a height, bitrate, fps, or stretch. Height
    is never defaulted to 480p. Full-resolution fps sampling uses a higher
    bitrate so kit colours stay readable.
    """

    clip_path = Path(clip_path)
    needs_window = start is not None or duration is not None
    needs_reencode = any(v is not None for v in (height, bitrate, fps)) or stretch
    if not needs_window and not needs_reencode:
        return clip_path.read_bytes()

    import tempfile

    with tempfile.TemporaryDirectory(prefix="statman-enc-") as tmp:
        out = Path(tmp) / "model.mp4"
        cmd = ["ffmpeg", "-y", "-v", "error"]
        if start is not None:
            cmd += ["-ss", f"{max(0.0, float(start)):.3f}"]
        cmd += ["-i", str(clip_path)]
        if duration is not None:
            cmd += ["-t", f"{float(duration):.3f}"]
        if not needs_reencode:
            cmd += ["-c", "copy", "-avoid_negative_ts", "make_zero", str(out)]
        else:
            filters: list[str] = []
            if height is not None:
                filters.append(f"scale=-2:{int(height)}")
            sample_fps = float(fps) if fps is not None else None
            if sample_fps is not None:
                sample_fps = max(0.5, sample_fps)
                filters.append(f"fps={sample_fps:g}")
            if stretch and sample_fps is not None:
                filters.append(f"setpts={sample_fps:g}*PTS")
            cmd += ["-an"]
            if filters:
                cmd += ["-vf", ",".join(filters)]
            if stretch and sample_fps is not None:
                cmd += ["-r", "1", "-g", "5"]
            if bitrate:
                encode_bitrate = bitrate
            elif height is None:
                encode_bitrate = "2500k"
            else:
                encode_bitrate = "150k"
            cmd += [
                "-c:v", "libx264", "-preset", "veryfast", "-b:v", encode_bitrate, "-maxrate", encode_bitrate,
                "-bufsize", encode_bitrate, "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out),
            ]
        subprocess.run(cmd, check=True, env=_ffmpeg_env(), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        return out.read_bytes()
