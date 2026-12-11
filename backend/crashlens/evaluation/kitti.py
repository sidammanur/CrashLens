"""KITTI raw (synced+rectified) loader: left colour camera frames, OXTS forward speed and camera calibration.

KITTI raw is licensed CC BY-NC-SA 3.0 (noncommercial). Cite: Geiger, Lenz, Stiller, Urtasun, "Vision meets
Robotics: The KITTI Dataset", IJRR 2013. The data is downloaded by scripts/kitti_download.py, never committed.

Layout of one drive (after unzipping into <root>):
  <root>/<date>/calib_cam_to_cam.txt
  <root>/<date>/<date>_drive_<NNNN>_sync/image_02/data/0000000000.png ...
  <root>/<date>/<date>_drive_<NNNN>_sync/image_02/timestamps.txt
  <root>/<date>/<date>_drive_<NNNN>_sync/oxts/data/0000000000.txt ...  (30 floats; index 8 = vf, forward m/s)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

OXTS_VF = 8  # forward velocity, m/s (parallel to earth surface)
CAMERA_HEIGHT_M = 1.65  # KITTI's colour cameras, from the published sensor setup


@dataclass
class Drive:
    name: str
    frames: list[Path]
    t: np.ndarray  # seconds from the first frame
    speed: np.ndarray  # OXTS forward speed, m/s, one per frame
    P: np.ndarray  # 3x4 projection matrix of the rectified left colour camera (P_rect_02)
    size: tuple[int, int]  # (width, height)


def _stamp(s: str) -> float:
    s = s.strip()
    base, _, frac = s.partition(".")
    dt = datetime.strptime(base, "%Y-%m-%d %H:%M:%S")
    return dt.timestamp() + (float("0." + frac) if frac else 0.0)


def read_timestamps(path: Path) -> np.ndarray:
    ts = np.array([_stamp(ln) for ln in path.read_text().splitlines() if ln.strip()])
    return ts - ts[0]


def read_oxts_speed(oxts_dir: Path) -> np.ndarray:
    files = sorted((oxts_dir / "data").glob("*.txt"))
    return np.array([float(f.read_text().split()[OXTS_VF]) for f in files])


def read_projection(calib_file: Path, cam: str = "02") -> tuple[np.ndarray, tuple[int, int]]:
    vals = {}
    for ln in calib_file.read_text().splitlines():
        key, _, rest = ln.partition(":")
        vals[key.strip()] = rest.split()
    P = np.array([float(x) for x in vals[f"P_rect_{cam}"]]).reshape(3, 4)
    w, h = (int(round(float(x))) for x in vals[f"S_rect_{cam}"])
    return P, (w, h)


def load_drive(root: Path, name: str) -> Drive:
    """name like 2011_09_26_drive_0001."""
    date = name[:10]
    d = root / date / f"{name}_sync"
    frames = sorted((d / "image_02" / "data").glob("*.png"))
    t = read_timestamps(d / "image_02" / "timestamps.txt")
    speed = read_oxts_speed(d / "oxts")
    P, size = read_projection(root / date / "calib_cam_to_cam.txt")
    n = min(len(frames), len(t), len(speed))
    if n < 20:
        raise ValueError(f"{name}: only {n} synced frames")
    return Drive(name, frames[:n], t[:n], speed[:n], P, size)


def ground_points(
    P: np.ndarray,
    cam_height: float = CAMERA_HEIGHT_M,
    width_m: float = 3.5,
    near: float = 8.0,
    far: float = 20.0,
    pitch_deg: float = 0.0,
) -> list[list[float]]:
    """Pixel positions of a width_m x (far - near) rectangle on a flat road ahead, in the click order the app uses
    (near-left, near-right, far-right, far-left). Assumes the camera is level unless pitch_deg (down positive) is
    given. These stand in for a user's four clicks; they do not sit on painted lines."""
    c, s = np.cos(np.radians(pitch_deg)), np.sin(np.radians(pitch_deg))
    out = []
    for x, z in ((-width_m / 2, near), (width_m / 2, near), (width_m / 2, far), (-width_m / 2, far)):
        y = cam_height  # camera frame: x right, y down, z forward
        yc, zc = c * y - s * z, s * y + c * z  # rotate the road into a pitched-down camera
        u, v, w = P @ np.array([x, yc, zc, 1.0])
        out.append([float(u / w), float(v / w)])
    return out


def write_video(drive: Drive, out: Path) -> float:
    """Encode the drive's frames as an mp4 at their mean rate (the pipeline reads video). Returns the fps used."""
    fps = float((len(drive.t) - 1) / (drive.t[-1] - drive.t[0]))
    w, h = drive.size
    vw = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    try:
        for f in drive.frames:
            img = cv2.imread(str(f))
            if img.shape[1] != w or img.shape[0] != h:
                img = cv2.resize(img, (w, h))
            vw.write(img)
    finally:
        vw.release()
    return fps
