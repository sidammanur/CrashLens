"""The pipeline's own-speed estimate for a stretch of video, given four calibration points.

This calls the same functions `reconstruct()` uses for the camera car (homography -> camera -> windowed feature
tracking with bird's-eye fallback -> line-scan speedometer -> integration -> Kalman/RTS smoothing), without needing
a second vehicle or a crash, so it can be scored against any speed log.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from ..pipeline import reconstruct as rc
from ..schemas import DetFrame, Detections
from ..pipeline.decode import open_video


def ego_speed_series(
    video_path: Path,
    points,
    width_m: float,
    length_m: float,
    *,
    t0: float = 0.0,
    duration: float | None = None,
    out_fps: int = 10,
    hood_row: int | None = None,
) -> dict:
    """Returns {"t": video times (s), "speed": m/s, "tracked_fraction": share of video steps measured directly}."""
    cap = open_video(str(video_path))
    if not cap.isOpened():
        raise FileNotFoundError(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise ValueError(f"can't read {video_path}")
    h, w = frame.shape[:2]
    duration = min(duration if duration is not None else total - t0, total - t0 - 1.0 / fps)
    n = int(duration * out_fps) + 1
    H = rc.homography(points, width_m, length_m)
    cam = rc.solve_camera(H, w, h)
    bev = rc.make_bev(cam, rc.lane_lateral_range(cam, width_m, length_m))
    dets = Detections(
        evidence_sha256="",
        fps=out_fps,
        width=w,
        height=h,
        model="none",
        frames=[DetFrame(i=i, t=i / out_fps, objects=[]) for i in range(n)],
        tracks=[],
    )
    res = rc.ego_from_video(
        video_path,
        fps,
        t0,
        n,
        out_fps,
        cam,
        bev,
        None,
        dets,
        impact_t_clip=duration + 60.0,
        line_width_m=width_m,
        hood_row=hood_row,
    )
    if res is None:
        raise ValueError("ego-motion could not be measured on this video")
    poses, good, steps = res
    t = np.arange(n) / out_fps
    states, _ = rc.kalman_smooth(t, [p[:2] for p in poses], [0.12] * n, accel_std=2.5)
    speed = np.hypot(states[:, 2], states[:, 3])
    return {"t": t + t0, "speed": speed, "tracked_fraction": good / max(1, steps), "camera_height_m": cam.cam_height}
