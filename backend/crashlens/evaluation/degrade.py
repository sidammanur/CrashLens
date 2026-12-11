"""Dashcam-like degradations of clean dataset frames, made on the fly for the realism sweep (never saved to git).

Each degradation takes the clean frames and their rate and returns new frames and a rate; write_video() then
encodes them with H.264 (the bundled ffmpeg from imageio-ffmpeg) at a quality level: CRF_CLEAN for every variant
except "h264_heavy", which uses CRF_HEAVY. The pipeline reads that video exactly as it reads an upload.

  clean        the dataset frames, visually lossless H.264
  h264_heavy   heavy compression (blocking, smeared road texture), like a re-shared or low-bitrate clip
  scale_0.67   downscaled by 2/3: what 1080p -> 720p does to a dashcam's pixels
  scale_0.44   downscaled by 4/9: 1080p -> 480p
  barrel       uncorrected wide-angle lens: radial barrel distortion (the app assumes a pinhole camera)
  fps_half     half the frame rate (KITTI: 10 -> 5 fps; Argoverse 2: 20 -> 10 fps)
  fps_15       15 fps (only for sources above 15 fps)
  motion_blur  a 9-pixel vertical motion blur (road texture below the horizon moves mostly vertically)
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np

CRF_CLEAN = 18
CRF_HEAVY = 40
BARREL_K = 0.25  # radial barrel strength (see _barrel_maps); with KITTI's lens it pulls the image corners in by ~17 %
BARREL_F_FRAC = 0.58  # focal length as a fraction of the width (KITTI's colour camera: 721.5 px / 1242 px)
BLUR_PX = 9
KINDS = ("clean", "h264_heavy", "scale_0.67", "scale_0.44", "barrel", "fps_half", "fps_15", "motion_blur")


def _focal(w: int) -> float:
    return BARREL_F_FRAC * w


def _barrel_maps(w: int, h: int) -> tuple[np.ndarray, np.ndarray]:
    """For each pixel of the distorted output, where it samples the pinhole frame: radius r (normalised by the
    focal length, from the centre) samples r * (1 + BARREL_K * r^2). The centre stays, the edges are pulled in."""
    f = _focal(w)
    xs, ys = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    xn, yn = (xs - w / 2) / f, (ys - h / 2) / f
    g = 1 + BARREL_K * (xn * xn + yn * yn)
    return (w / 2 + f * xn * g).astype(np.float32), (h / 2 + f * yn * g).astype(np.float32)


def distort_points(pts: np.ndarray, w: int, h: int) -> np.ndarray:
    """Pinhole pixels -> where they land in the barrel-distorted frame (inverse of the map above, by Newton)."""
    f = _focal(w)
    p = (np.atleast_2d(np.asarray(pts, float)) - [w / 2, h / 2]) / f
    ru = np.hypot(p[:, 0], p[:, 1])
    rd = ru.copy()
    for _ in range(30):  # solve rd * (1 + k rd^2) = ru (monotonic, one root)
        rd -= (rd * (1 + BARREL_K * rd * rd) - ru) / (1 + 3 * BARREL_K * rd * rd)
    s = np.where(ru > 1e-12, rd / np.where(ru > 1e-12, ru, 1), 1.0)
    return p * s[:, None] * f + [w / 2, h / 2]


def apply(frames: list[np.ndarray], fps: float, kind: str) -> tuple[list[np.ndarray], float]:
    if kind in ("clean", "h264_heavy"):
        return frames, fps
    if kind.startswith("scale_"):
        s = float(kind.split("_")[1])
        h, w = frames[0].shape[:2]
        size = (int(round(w * s)), int(round(h * s)))
        return [cv2.resize(f, size, interpolation=cv2.INTER_AREA) for f in frames], fps
    if kind == "barrel":
        h, w = frames[0].shape[:2]
        mx, my = _barrel_maps(w, h)
        return [
            cv2.remap(f, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0) for f in frames
        ], fps
    if kind == "fps_half":
        return frames[::2], fps / 2
    if kind == "fps_15":
        if fps <= 15:
            raise ValueError(f"source is {fps:g} fps: 15 fps is not a reduction")
        idx = np.round(np.arange(0, len(frames), fps / 15.0)).astype(int)
        return [frames[i] for i in idx if i < len(frames)], 15.0
    if kind == "motion_blur":
        k = np.zeros((BLUR_PX, BLUR_PX), np.float32)
        k[:, BLUR_PX // 2] = 1.0 / BLUR_PX
        return [cv2.filter2D(f, -1, k) for f in frames], fps
    raise ValueError(f"unknown degradation {kind!r} (one of {', '.join(KINDS)})")


def ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def write_video(frames, fps: float, out: Path, crf: int = CRF_CLEAN) -> dict:
    """H.264 (yuv420p) via ffmpeg from a list or any iterable of frames (streamed: a long or large-frame log never
    sits in memory). Returns {"kbps": measured bitrate of the written file, "crf": crf, "frames": count}."""
    it = iter(frames)
    first = next(it)
    h, w = first.shape[:2]
    w2, h2 = w - w % 2, h - h % 2  # yuv420p needs even sizes
    cmd = [
        ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w2}x{h2}",
        "-r", f"{fps:g}", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
        "-pix_fmt", "yuv420p", str(out),
    ]  # fmt: skip
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    count = 0
    for f in _chain(first, it):
        proc.stdin.write(np.ascontiguousarray(f[:h2, :w2]).tobytes())
        count += 1
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed writing {out}")
    seconds = count / fps
    return {"kbps": round(out.stat().st_size * 8 / 1000 / seconds, 1), "crf": crf, "frames": count}


def _chain(first, rest):
    yield first
    yield from rest
