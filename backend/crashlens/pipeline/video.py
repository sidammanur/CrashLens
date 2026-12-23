"""OpenCV helpers: probing, the single analysis pass (jolt series + scrub thumbnails), frame extraction."""

from __future__ import annotations

import math
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import cv2
import numpy as np
from .decode import open_video

JOLT_WIDTH = 160
THUMB_WIDTH = 320
THUMB_FPS = 2.0
MAX_THUMBS = 240  # long videos get a sparser strip
SCAN_FPS = (
    15.0  # long videos: the jolt search samples at most this often (a crash shakes the camera for several frames)
)
CROP_BEFORE_S = 10.0
CROP_AFTER_S = 5.0
OUT_FPS = 10
JPEG_QUALITY_FRAME = 90
JPEG_QUALITY_THUMB = 75


class VideoError(ValueError):
    """The file is not a usable video."""


@dataclass(frozen=True)
class Probe:
    fps: float
    frame_count: int
    duration_s: float
    width: int
    height: int


def probe(path: Path) -> Probe:
    """Container metadata, verified by actually decoding the first frame."""
    cap = open_video(str(path))
    try:
        if not cap.isOpened():
            raise VideoError(
                "This file couldn't be opened as a video. Export it again as .mp4 or .mov and upload that."
            )
        ok, frame = cap.read()
        if not ok or frame is None:
            raise VideoError(
                "No pictures could be read from this file; it may be damaged. Export it again as .mp4 or .mov."
            )
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        h, w = frame.shape[:2]
    finally:
        cap.release()
    if not (1.0 <= fps <= 240.0) or n < 1:
        raise VideoError(
            f"The video's frame rate or length looks wrong ({fps} frames a second, {n} frames). Export it again as "
            ".mp4 or .mov."
        )
    return Probe(fps=fps, frame_count=n, duration_s=n / fps, width=w, height=h)


def _resize_to_width(img: np.ndarray, width: int) -> np.ndarray:
    h, w = img.shape[:2]
    return cv2.resize(img, (width, max(1, round(h * width / w))), interpolation=cv2.INTER_AREA)


def jolt(prev_gray: np.ndarray, gray: np.ndarray) -> float:
    """Mean absolute difference between two small grayscale frames."""
    return float(np.mean(np.abs(gray.astype(np.int16) - prev_gray.astype(np.int16))))


@dataclass(frozen=True)
class Scan:
    frames_read: int
    jolt_times: np.ndarray  # time of the later frame of each consecutive pair
    jolt_values: np.ndarray
    thumbs: list[str]


def thumb_rate(duration_s: float) -> float:
    """Scrub-strip rate: 2 fps for short clips, sparser so a long video stays at about MAX_THUMBS thumbnails."""
    return min(THUMB_FPS, max(0.05, MAX_THUMBS / max(duration_s, 1e-6)))


def scan(
    path: Path,
    fps: float,
    thumbs_dir: Path,
    on_progress: Callable[[float], None] | None = None,
    total_hint: int = 0,
    thumb_fps: float = THUMB_FPS,
) -> Scan:
    """One decoding pass: jolt series between consecutive *sampled* frames (every frame up to SCAN_FPS; longer
    gaps are skipped with grab(), which doesn't decode the picture) and a JPEG scrub strip at `thumb_fps`."""
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    cap = open_video(str(path))
    step = max(1, round(fps / SCAN_FPS))
    times: list[float] = []
    vals: list[float] = []
    thumbs: list[str] = []
    prev: np.ndarray | None = None
    next_thumb_t = 0.0
    i = 0
    try:
        while True:
            t = i / fps
            need_thumb = t + 1e-9 >= next_thumb_t
            if i % step != 0 and not need_thumb:
                if not cap.grab():
                    break
                i += 1
                continue
            ok, frame = cap.read()
            if not ok:
                break
            if i % step == 0:
                gray = cv2.cvtColor(_resize_to_width(frame, JOLT_WIDTH), cv2.COLOR_BGR2GRAY)
                if prev is not None:
                    times.append(t)
                    vals.append(jolt(prev, gray))
                prev = gray
            if need_thumb:
                name = f"{len(thumbs):04d}.jpg"
                cv2.imwrite(
                    str(thumbs_dir / name),
                    _resize_to_width(frame, THUMB_WIDTH),
                    [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY_THUMB],
                )
                thumbs.append(name)
                next_thumb_t += 1.0 / thumb_fps
            i += 1
            if on_progress and total_hint and i % 30 == 0:
                on_progress(min(1.0, i / total_hint))
    finally:
        cap.release()
    return Scan(i, np.asarray(times), np.asarray(vals), thumbs)


def crop_window(t: float, duration_s: float) -> tuple[float, float]:
    return max(0.0, t - CROP_BEFORE_S), min(duration_s, t + CROP_AFTER_S)


FFMPEG_MISSING = (
    "This computer can't save a cropped copy of the video: its OpenCV has no H.264 encoder and ffmpeg isn't installed. "
    "Install ffmpeg (macOS: brew install ffmpeg; Ubuntu or Debian: sudo apt install ffmpeg; Windows: winget install "
    "ffmpeg), then try again."
)


def find_ffmpeg() -> str | None:
    """The system ffmpeg, if installed. It is run as a separate program, never bundled or linked (docs/licensing.md)."""
    return shutil.which("ffmpeg")


def _opencv_writer(path: Path, fps: float, size: tuple[int, int]):
    return cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"avc1"), fps, size)


def write_crop(path: Path, fps: float, start_s: float, end_s: float, out: Path, max_width: int = 1280) -> None:
    """Re-encode [start, end] of the source as browser-playable H.264, scaled to at most max_width: with OpenCV's
    encoder when it has one (macOS), else with the system ffmpeg (libx264; the Linux opencv-python wheels ship without
    an H.264 encoder). The original file is never modified (it's the hashed evidence)."""
    tmp = out.with_suffix(".tmp.mp4")
    if not _write_crop_opencv(path, fps, start_s, end_s, tmp, max_width):
        tmp.unlink(missing_ok=True)
        _write_crop_ffmpeg(path, fps, start_s, end_s, tmp, max_width)
    if not tmp.is_file() or tmp.stat().st_size == 0:
        tmp.unlink(missing_ok=True)
        raise VideoError("Couldn't save a cropped copy of the video around the crash.")
    tmp.replace(out)


def _write_crop_opencv(path: Path, fps: float, start_s: float, end_s: float, tmp: Path, max_width: int) -> bool:
    """False if OpenCV has no H.264 encoder (nothing written)."""
    cap = cv2.VideoCapture(str(path))
    writer = None
    try:
        first = max(0, int(round(start_s * fps)))
        last = int(round(end_s * fps))
        cap.set(cv2.CAP_PROP_POS_FRAMES, first)
        for _ in range(first, last):
            ok, frame = cap.read()
            if not ok:
                break
            if frame.shape[1] > max_width:
                frame = _resize_to_width(frame, max_width)
            if writer is None:
                h, w = frame.shape[:2]
                writer = _opencv_writer(tmp, fps, (w - w % 2, h - h % 2))
                if not writer.isOpened():
                    return False
            writer.write(frame[: frame.shape[0] - frame.shape[0] % 2, : frame.shape[1] - frame.shape[1] % 2])
    finally:
        cap.release()
        if writer is not None:
            writer.release()
    return True


def _write_crop_ffmpeg(path: Path, fps: float, start_s: float, end_s: float, tmp: Path, max_width: int) -> None:
    exe = find_ffmpeg()
    if exe is None:
        raise VideoError(FFMPEG_MISSING)
    first, last = max(0, int(round(start_s * fps))), int(round(end_s * fps))  # the same frames OpenCV would write
    cmd = [
        exe, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{first / fps:.3f}", "-i", str(path), "-t", f"{(last - first) / fps:.3f}",
        "-vf", f"scale='min({max_width},iw)':-2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-an", "-movflags", "+faststart", str(tmp),
    ]  # fmt: skip
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=600, check=False)
    if res.returncode != 0:
        tmp.unlink(missing_ok=True)
        tail = (res.stderr or "").strip().splitlines()[-1:] or ["no message"]
        raise VideoError(f"ffmpeg couldn't save a cropped copy of the video ({tail[0]}).")


def window_times(
    impact_t: float, duration_s: float, before: float = 5.0, after: float = 2.0
) -> tuple[float, float, list[float]]:
    """[t-5, t+2] clamped to the clip, sampled at 10 fps (half-open: 7 s -> 70 samples)."""
    start = max(0.0, impact_t - before)
    end = min(duration_s, impact_t + after)
    n = max(1, math.ceil(round((end - start) * OUT_FPS, 6)))
    return start, end, [round(start + k / OUT_FPS, 4) for k in range(n)]


def extract(
    path: Path,
    fps: float,
    frame_count: int,
    src_times: list[float],
    out_dir: Path,
    on_progress: Callable[[float], None] | None = None,
    keep: list | None = None,
    crop: tuple[int, int, int, int] | None = None,
) -> None:
    """Write the nearest source frame for each requested time as full-resolution JPEGs (000.jpg ...).
    If `keep` is a list, the decoded frames (BGR arrays, before JPEG compression) are appended to it too.
    `crop` = (x, y, w, h): only the road camera's panel of an edited / broadcast video is kept."""
    out_dir.mkdir(parents=True, exist_ok=True)
    wanted = [min(frame_count - 1, max(0, round(t * fps))) for t in src_times]
    cap = open_video(str(path))
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES, wanted[0])
        pos = wanted[0]
        last: np.ndarray | None = None
        for n, idx in enumerate(wanted):
            while pos <= idx:
                ok, frame = cap.read()
                if not ok:
                    break
                last = frame
                pos += 1
            if last is None:
                raise VideoError(
                    "Couldn't read the frames around the crash. Try another impact time, or export the video again."
                )
            out = last if crop is None else last[crop[1] : crop[1] + crop[3], crop[0] : crop[0] + crop[2]]
            # If decoding ended early, the last decoded frame is repeated.
            cv2.imwrite(str(out_dir / f"{n:03d}.jpg"), out, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY_FRAME])
            if keep is not None:
                keep.append(out)
            if on_progress:
                on_progress((n + 1) / len(wanted))
    finally:
        cap.release()
