"""OpenCV helpers: probing, the single analysis pass (jolt series + scrub thumbnails), frame extraction."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

JOLT_WIDTH = 160
THUMB_WIDTH = 320
THUMB_FPS = 2.0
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
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise VideoError("OpenCV could not open this file as a video")
        ok, frame = cap.read()
        if not ok or frame is None:
            raise VideoError("no decodable frames in this file")
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        h, w = frame.shape[:2]
    finally:
        cap.release()
    if not (1.0 <= fps <= 240.0) or n < 1:
        raise VideoError(f"implausible video metadata (fps={fps}, frames={n})")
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


def scan(
    path: Path,
    fps: float,
    thumbs_dir: Path,
    on_progress: Callable[[float], None] | None = None,
    total_hint: int = 0,
) -> Scan:
    """One decoding pass: consecutive-frame jolt series and a 2 fps JPEG scrub strip."""
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(path))
    times: list[float] = []
    vals: list[float] = []
    thumbs: list[str] = []
    prev: np.ndarray | None = None
    next_thumb_t = 0.0
    i = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            t = i / fps
            gray = cv2.cvtColor(_resize_to_width(frame, JOLT_WIDTH), cv2.COLOR_BGR2GRAY)
            if prev is not None:
                times.append(t)
                vals.append(jolt(prev, gray))
            prev = gray
            if t + 1e-9 >= next_thumb_t:
                name = f"{len(thumbs):04d}.jpg"
                cv2.imwrite(str(thumbs_dir / name), _resize_to_width(frame, THUMB_WIDTH),
                            [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY_THUMB])
                thumbs.append(name)
                next_thumb_t += 1.0 / THUMB_FPS
            i += 1
            if on_progress and total_hint and i % 15 == 0:
                on_progress(min(1.0, i / total_hint))
    finally:
        cap.release()
    return Scan(i, np.asarray(times), np.asarray(vals), thumbs)


def window_times(impact_t: float, duration_s: float, before: float = 5.0, after: float = 2.0) -> tuple[float, float, list[float]]:
    """[t-5, t+2] clamped to the clip, sampled at 10 fps (half-open: 7 s -> 70 samples)."""
    start = max(0.0, impact_t - before)
    end = min(duration_s, impact_t + after)
    n = max(1, math.ceil(round((end - start) * OUT_FPS, 6)))
    return start, end, [round(start + k / OUT_FPS, 4) for k in range(n)]


def extract(path: Path, fps: float, frame_count: int, src_times: list[float], out_dir: Path,
            on_progress: Callable[[float], None] | None = None) -> None:
    """Write the nearest source frame for each requested time as full-resolution JPEGs (000.jpg ...)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    wanted = [min(frame_count - 1, max(0, round(t * fps))) for t in src_times]
    cap = cv2.VideoCapture(str(path))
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
                raise VideoError("could not decode frames for the requested window")
            # If decoding ended early, the last decoded frame is repeated.
            cv2.imwrite(str(out_dir / f"{n:03d}.jpg"), last, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY_FRAME])
            if on_progress:
                on_progress((n + 1) / len(wanted))
    finally:
        cap.release()
