"""KITTI tracking loader on a tiny synthetic sequence (written here; no KITTI data is needed or committed)."""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
import pytest

from crashlens.evaluation import kitti_tracking as kt

F = 721.5377
P2 = [F, 0, 609.5593, 44.85728, 0, F, 172.854, 0.2163791, 0, 0, 1, 0.002745884]


def _write_seq(root: Path, n: int = 8, ego_v: float = 10.0, other_v: float = 4.0) -> None:
    tr = root / "training"
    (tr / "image_02" / "0000").mkdir(parents=True)
    for d in ("label_02", "calib", "oxts"):
        (tr / d).mkdir(parents=True)
    for i in range(n):
        cv2.imwrite(str(tr / "image_02" / "0000" / f"{i:06d}.png"), np.zeros((20, 40, 3), np.uint8))
    (tr / "calib" / "0000.txt").write_text(
        "P2: " + " ".join(map(str, P2)) + "\n"
        "R_rect 1 0 0 0 1 0 0 0 1\n"
        # velodyne x forward, y left, z up -> camera x right, y down, z forward
        "Tr_velo_cam 0 -1 0 0 0 0 -1 0 1 0 0 0\n"
        "Tr_imu_velo 1 0 0 0 0 1 0 0 0 0 1 0\n"
    )
    # Heading east (yaw 0) at ego_v m/s: longitude grows by ego_v / (R cos lat) per second.
    lat0, lon0 = 49.0, 8.4
    rows = []
    for i in range(n):
        dlon = math.degrees(ego_v * i / kt.FPS / (kt.EARTH_R * math.cos(math.radians(lat0))))
        vals = [lat0, lon0 + dlon, 110.0, 0, 0, 0, 0, 0, ego_v] + [0] * 21
        rows.append(" ".join(f"{v:.12f}" for v in vals))
    (tr / "oxts" / "0000.txt").write_text("\n".join(rows) + "\n")
    # One car 20 m ahead, 1.5 m right, driving the same way at other_v (so it falls back by ego_v - other_v).
    lines = ["0 -1 DontCare -1 -1 -10 1 1 2 2 -1 -1 -1 -1000 -1000 -1000 -10"]
    for i in range(n):
        z = 20.0 - (ego_v - other_v) * i / kt.FPS
        lines.append(f"{i} 3 Car 0 0 0 100 100 200 160 1.5 1.8 4.2 1.5 1.65 {z:.4f} 0")
    lines.append("2 7 Pedestrian 0 0 0 10 10 20 40 1.7 0.6 0.8 -3 1.65 9 0")
    (tr / "label_02" / "0000.txt").write_text("\n".join(lines) + "\n")


def test_loads_sequence_and_ground_truth(tmp_path):
    _write_seq(tmp_path)
    seq = kt.load_sequence(tmp_path, "0000")
    assert len(seq.frames) == 8 and seq.size == (40, 20)
    assert np.allclose(seq.t[:3], [0.0, 0.1, 0.2])
    assert np.allclose(seq.ego_speed, 10.0)
    assert seq.cam2_offset_x == pytest.approx(44.85728 / F)
    assert {lb.kind for lb in seq.labels} == {"Car", "Pedestrian"}  # DontCare dropped

    gt = kt.ground_truth_tracks(seq)
    assert list(gt) == [3]  # vehicles only
    car = gt[3]
    assert car["ego"][0] == pytest.approx([1.5 - seq.cam2_offset_x, 20.0])
    # World speed of the car = 4 m/s (ego 10 m/s minus closing 6 m/s), from the OXTS poses.
    speeds = [s for s in car["speed"] if s is not None]
    assert len(speeds) == 4  # +-2 frames needed: frames 2..5 of 0..7
    assert speeds == pytest.approx([4.0] * 4, abs=0.02)


def test_missing_sequence_is_a_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        kt.load_sequence(tmp_path, "0005")
