"""KITTI tracking benchmark (training split): left colour frames, 3D labels of the other road users, camera
calibration and the OXTS GPS/IMU record of the camera car, for each of the 21 sequences.

KITTI is licensed CC BY-NC-SA 3.0 (noncommercial, attribution, share-alike). Cite: Geiger, Lenz, Urtasun, "Are we
ready for Autonomous Driving? The KITTI Vision Benchmark Suite", CVPR 2012 (the tracking benchmark), and Geiger,
Lenz, Stiller, Urtasun, "Vision meets Robotics: The KITTI Dataset", IJRR 2013 (the raw recordings and OXTS). The data
lives in backend/data/kitti_tracking (gitignored) and is never committed.

The tracking sequences are cut from KITTI raw drives; data_tracking_oxts.zip carries the raw drives' OXTS records
for exactly the frames of each sequence (one line per image), so that is the GPS/IMU truth used here.

Layout (after unzipping the four tracking zips into <root>):
  <root>/training/image_02/<seq>/000000.png ...      10 Hz
  <root>/training/label_02/<seq>.txt                 frame track type trunc occ alpha x1 y1 x2 y2 h w l x y z ry
  <root>/training/calib/<seq>.txt                    P0..P3, R_rect, Tr_velo_cam, Tr_imu_velo
  <root>/training/oxts/<seq>.txt                     30 values per frame (index 8 = vf, forward m/s)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

FPS = 10.0  # the tracking benchmark's frame rate (the raw drives' synced rate)
OXTS_VF = 8
CAMERA_HEIGHT_M = 1.65  # KITTI's cameras above the road (published sensor setup)
VEHICLE_TYPES = ("Car", "Van", "Truck")  # labelled classes that CrashLens treats as a vehicle
EARTH_R = 6378137.0


@dataclass
class Label:
    frame: int
    track: int
    kind: str
    truncated: float
    occluded: int
    bbox: tuple[float, float, float, float]  # x1 y1 x2 y2, pixels of image_02
    dims: tuple[float, float, float]  # height, width, length (m)
    loc: np.ndarray  # bottom centre of the 3D box, rectified camera-0 frame (x right, y down, z forward), m
    ry: float


@dataclass
class Sequence:
    name: str
    frames: list[Path]
    t: np.ndarray
    ego_speed: np.ndarray  # OXTS forward speed, m/s, one per frame
    poses: np.ndarray  # (n, 4, 4) rectified camera 0 -> world (metres, local Mercator, z up)
    P2: np.ndarray  # 3x4 projection of the rectified left colour camera
    size: tuple[int, int]  # (width, height)
    labels: list[Label] = field(default_factory=list)

    @property
    def cam2_offset_x(self) -> float:
        """Camera 2's lateral offset from camera 0 (m): X_cam2 = X_cam0 + offset (P2 = K [I | t])."""
        return float(self.P2[0, 3] / self.P2[0, 0])


def read_calib(path: Path) -> dict[str, np.ndarray]:
    out = {}
    for ln in path.read_text().splitlines():
        if not ln.strip():
            continue
        key, *vals = ln.replace(":", " ").split()
        out[key] = np.array([float(v) for v in vals])
    return out


def _hom(m34: np.ndarray) -> np.ndarray:
    T = np.eye(4)
    T[:3, :] = m34.reshape(3, 4)
    return T


def oxts_poses(oxts: np.ndarray) -> np.ndarray:
    """IMU -> world (4x4) per frame, as in the KITTI devkit (Mercator scale from the first frame's latitude),
    translated so the first frame is at the origin."""
    scale = math.cos(math.radians(oxts[0, 0]))
    out = []
    for lat, lon, alt, roll, pitch, yaw in oxts[:, :6]:
        tx = scale * EARTH_R * math.radians(lon)
        ty = scale * EARTH_R * math.log(math.tan(math.radians(90 + lat) / 2))
        cr, sr = math.cos(roll), math.sin(roll)
        cp, sp = math.cos(pitch), math.sin(pitch)
        cy, sy = math.cos(yaw), math.sin(yaw)
        Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
        Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
        T = np.eye(4)
        T[:3, :3] = Rz @ Ry @ Rx
        T[:3, 3] = (tx, ty, alt)
        out.append(T)
    P = np.array(out)
    P[:, :3, 3] -= P[0, :3, 3].copy()
    return P


def read_labels(path: Path) -> list[Label]:
    labels = []
    for ln in path.read_text().splitlines():
        p = ln.split()
        if len(p) < 17 or p[2] == "DontCare":
            continue
        labels.append(
            Label(
                frame=int(p[0]),
                track=int(p[1]),
                kind=p[2],
                truncated=float(p[3]),
                occluded=int(p[4]),
                bbox=tuple(float(v) for v in p[6:10]),  # type: ignore[arg-type]
                dims=tuple(float(v) for v in p[10:13]),  # type: ignore[arg-type]
                loc=np.array([float(v) for v in p[13:16]]),
                ry=float(p[16]),
            )
        )
    return labels


def load_sequence(root: Path, seq: str) -> Sequence:
    """seq like "0000"."""
    tr = root / "training"
    frames = sorted((tr / "image_02" / seq).glob("*.png"))
    if not frames:
        raise FileNotFoundError(tr / "image_02" / seq)
    oxts = np.atleast_2d(np.loadtxt(tr / "oxts" / f"{seq}.txt"))
    cal = read_calib(tr / "calib" / f"{seq}.txt")
    P2 = cal["P2"].reshape(3, 4)
    R_rect = np.eye(4)
    R_rect[:3, :3] = cal["R_rect"].reshape(3, 3)
    cam_to_imu = np.linalg.inv(R_rect @ _hom(cal["Tr_velo_cam"]) @ _hom(cal["Tr_imu_velo"]))
    imu_world = oxts_poses(oxts)
    n = min(len(frames), len(oxts))
    img = cv2.imread(str(frames[0]))
    return Sequence(
        name=seq,
        frames=frames[:n],
        t=np.arange(n) / FPS,
        ego_speed=oxts[:n, OXTS_VF],
        poses=np.array([imu_world[i] @ cam_to_imu for i in range(n)]),
        P2=P2,
        size=(img.shape[1], img.shape[0]),
        labels=[lb for lb in read_labels(tr / "label_02" / f"{seq}.txt") if lb.frame < n],
    )


def ground_truth_tracks(seq: Sequence, kinds=VEHICLE_TYPES) -> dict[int, dict]:
    """Per labelled vehicle: frames, ego-frame centre (x right, y forward from camera 2, m), world position (m) and
    world speed (m/s, central difference over +-2 frames = 0.4 s; None at the ends or across a gap in the labels).
    """
    by: dict[int, list[Label]] = {}
    for lb in seq.labels:
        if lb.kind in kinds:
            by.setdefault(lb.track, []).append(lb)
    off = seq.cam2_offset_x
    out = {}
    for tid, lbs in sorted(by.items()):
        lbs.sort(key=lambda b: b.frame)
        fr = np.array([b.frame for b in lbs])
        world = np.array([(seq.poses[b.frame] @ np.r_[b.loc, 1.0])[:2] for b in lbs])
        speed: list[float | None] = []
        for k in range(len(lbs)):
            if k >= 2 and k + 2 < len(lbs) and fr[k + 2] - fr[k - 2] == 4:
                speed.append(float(np.linalg.norm(world[k + 2] - world[k - 2]) / (4 / FPS)))
            else:
                speed.append(None)
        out[tid] = {
            "kind": lbs[0].kind,
            "frames": fr,
            "bbox": np.array([b.bbox for b in lbs]),
            "occluded": np.array([b.occluded for b in lbs]),
            "truncated": np.array([b.truncated for b in lbs]),
            "ego": np.array([[b.loc[0] - off, b.loc[2]] for b in lbs]),
            "world": world,
            "speed": speed,
        }
    return out
