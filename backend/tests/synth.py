"""Synthetic dashcam-ish clips for tests (cv2.VideoWriter, mp4v)."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def make_video(
    path: Path,
    seconds: float = 8.0,
    fps: int = 30,
    shake_at: float | None = 5.0,
    size: tuple[int, int] = (320, 240),
    bumps: tuple[float, ...] = (),
) -> Path:
    """Textured road, a rectangle drifting across it, (optionally) a sudden 3-frame shake + flash, and milder
    one-frame jolts at the times in `bumps` (potholes)."""
    w, h = size
    rng = np.random.default_rng(7)
    road = rng.integers(60, 140, (h + 40, w + 40), dtype=np.uint8)
    road = cv2.GaussianBlur(road, (0, 0), 1.5)
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    assert writer.isOpened()
    shake_frame = None if shake_at is None else round(shake_at * fps)
    for i in range(round(seconds * fps)):
        dx = dy = 0
        flash = 0
        if shake_frame is not None and shake_frame <= i < shake_frame + 3:
            dx, dy, flash = (14, -9, 60) if (i - shake_frame) % 2 == 0 else (-12, 10, 60)
        elif any(round(b * fps) == i for b in bumps):
            dx, dy = 6, -4
        crop = road[20 + dy : 20 + dy + h, 20 + dx : 20 + dx + w]
        frame = cv2.cvtColor(np.clip(crop.astype(np.int16) + flash, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        x = int(20 + 6 * i / fps * 10) % (w - 60)
        cv2.rectangle(frame, (x + dx, 100 + dy), (x + 50 + dx, 140 + dy), (30, 30, 200), -1)
        writer.write(frame)
    writer.release()
    return path
