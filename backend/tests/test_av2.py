"""Argoverse 2 loader on a tiny synthetic log in AV2's own file format (no AV2 data is needed or committed)."""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pytest

from crashlens.evaluation import av2

FX, CX, CY, W, H = 1000.0, 400.0, 500.0, 800, 1000


def _write_log(root: Path, ego_v: float = 10.0, other_v: float = 4.0, n_cam: int = 41) -> Path:
    log = root / "val" / "log-1"
    cams = log / "sensors" / "cameras" / "ring_front_center"
    cams.mkdir(parents=True)
    (log / "calibration").mkdir()
    t0 = 1_000_000_000_000_000_000
    cam_ts = [t0 + int(k * 0.05e9) for k in range(n_cam)]  # 20 Hz
    for t in cam_ts:
        cv2.imwrite(str(cams / f"{t}.jpg"), np.zeros((H, W, 3), np.uint8))
    pose_ts = [t0 + int(k * 0.01e9) for k in range(n_cam * 5 + 5)]  # 100 Hz, heading east (+x city)
    pd.DataFrame(
        {"timestamp_ns": pose_ts, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0,
         "tx_m": [ego_v * (t - t0) / 1e9 for t in pose_ts], "ty_m": 0.0, "tz_m": 0.0}
    ).to_feather(log / "city_SE3_egovehicle.feather")  # fmt: skip
    pd.DataFrame(
        {"sensor_name": ["ring_front_center"], "fx_px": [FX], "fy_px": [FX], "cx_px": [CX], "cy_px": [CY],
         "k1": [0.0], "k2": [0.0], "k3": [0.0], "height_px": [H], "width_px": [W]}
    ).to_feather(log / "calibration" / "intrinsics.feather")  # fmt: skip
    # Camera looking along ego +x: camera z = ego x, camera x = -ego y, camera y = -ego z.
    R = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]], float)  # columns: camera axes in the ego frame
    qw = math.sqrt(1 + np.trace(R)) / 2
    q = (qw, (R[2, 1] - R[1, 2]) / (4 * qw), (R[0, 2] - R[2, 0]) / (4 * qw), (R[1, 0] - R[0, 1]) / (4 * qw))
    pd.DataFrame(
        {"sensor_name": ["ring_front_center"], "qw": [q[0]], "qx": [q[1]], "qy": [q[2]], "qz": [q[3]],
         "tx_m": [1.5], "ty_m": [0.0], "tz_m": [1.4]}
    ).to_feather(log / "calibration" / "egovehicle_SE3_sensor.feather")  # fmt: skip
    # One car driving east at other_v, 20 m ahead of the camera at t=0 and 2 m to its right (ego y = -2); ground at
    # ego z = -0.3, so its centre is at z = -0.3 + 0.75. Labels at 10 Hz, in the ego frame at their own time.
    rows = []
    for k in range(int(n_cam / 2) + 1):
        t = t0 + int(k * 0.1e9)
        s = (t - t0) / 1e9
        rows.append({"timestamp_ns": t, "track_uuid": "car-1", "category": "REGULAR_VEHICLE", "length_m": 4.5,
                     "width_m": 1.8, "height_m": 1.5, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0,
                     "tx_m": 1.5 + 20.0 + other_v * s - ego_v * s, "ty_m": -2.0, "tz_m": -0.3 + 0.75,
                     "num_interior_pts": 50})  # fmt: skip
    rows.append({"timestamp_ns": t0, "track_uuid": "ped", "category": "PEDESTRIAN", "length_m": 0.5, "width_m": 0.5,
                 "height_m": 1.7, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0, "tx_m": 8.0, "ty_m": 3.0, "tz_m": 0.5,
                 "num_interior_pts": 5})  # fmt: skip
    pd.DataFrame(rows).to_feather(log / "annotations.feather")
    return log


def test_loads_a_log_and_its_ground_truth_at_the_analysis_rate(tmp_path):
    log = av2.load_log(_write_log(tmp_path))
    assert log.src_fps == pytest.approx(20.0)
    assert log.size == (W, H) and log.fx == FX
    assert log.cam_height == pytest.approx(1.4 + 0.3, abs=1e-6)  # ground from the labelled vehicles
    assert len(log.t) == 20  # 2 s of 20 Hz video at the 10-fps analysis rate
    assert log.ego_speed[5:15] == pytest.approx([10.0] * 10, abs=1e-6)
    assert log.yaw == pytest.approx([0.0] * len(log.t), abs=1e-9)
    gt = av2.ground_truth(log)
    assert list(gt) == ["car-1"]  # vehicles only
    car = gt["car-1"]
    assert car["frames"][0] == 0
    # Camera car's frame: right, forward from the camera's ground point. At t=0: 2 m right, 20 m ahead.
    assert car["ego"][0] == pytest.approx([2.0, 20.0], abs=1e-6)
    k = list(car["frames"]).index(10)  # t = 1 s: 20 + (4 - 10) * 1 = 14 m ahead
    assert car["ego"][k] == pytest.approx([2.0, 14.0], abs=1e-6)
    speeds = [s for s in car["speed"] if s is not None]
    assert speeds and speeds == pytest.approx([4.0] * len(speeds), abs=1e-6)
    # The 2D box is the projected cuboid: its bottom edge is the ground at the car's near end (20 m - 2.25 m).
    assert car["bbox"][0][3] == pytest.approx(CY + FX * 1.7 / (20.0 - 2.25), abs=1.0)


def test_oracle_points_project_the_ground_rectangle(tmp_path):
    log = av2.load_log(_write_log(tmp_path))
    cal = av2.oracle_calibration(log)
    (nlx, nly), (nrx, nry), (frx, fry), (flx, fly) = cal.points
    assert nly == pytest.approx(CY + FX * 1.7 / 8.0) and fly == pytest.approx(CY + FX * 1.7 / 20.0)
    assert nlx < CX < nrx and cal.oracle["f"] == FX and cal.oracle["cam_height"] == pytest.approx(1.7)


def _write_map(log: Path, half_w: float = 1.8, ground_z: float = -0.3) -> None:
    """A straight lane along +x (the ego's path) from x=-20 to x=200, boundaries at y = +-half_w, on the ground."""
    import json

    (log / "map").mkdir()
    seg = {
        "id": 1,
        "is_intersection": False,
        "lane_type": "VEHICLE",
        "left_lane_boundary": [{"x": -20.0, "y": half_w, "z": ground_z}, {"x": 200.0, "y": half_w, "z": ground_z}],
        "left_lane_mark_type": "DASHED_WHITE",
        "right_lane_boundary": [{"x": -20.0, "y": -half_w, "z": ground_z}, {"x": 200.0, "y": -half_w, "z": ground_z}],
        "right_lane_mark_type": "SOLID_WHITE",
        "successors": [],
        "predecessors": [],
    }
    (log / "map" / "log_map_archive_log-1____TST_city_1.json").write_text(
        json.dumps({"lane_segments": {"1": seg}, "pedestrian_crossings": {}, "drivable_areas": {}})
    )


def test_ideal_clicks_are_the_lane_boundaries_projected_into_the_camera(tmp_path):
    d = _write_log(tmp_path)
    _write_map(d)
    log = av2.load_log(d)
    pts, info = av2.ideal_clicks(log, 0)
    assert pts is not None, info
    (nlx, nly), (nrx, nry), (frx, fry), (flx, fly) = pts
    near, far = info["near_m"], info["far_m"]
    assert far > near > 0 and nly == pytest.approx(nry) and fly == pytest.approx(fry)
    # Pinhole (no distortion here): u = cx + fx * (-y) / x, v = cy + fx * 1.7 / x, x measured from the camera.
    assert nlx == pytest.approx(CX - FX * 1.8 / near, abs=0.5) and nrx == pytest.approx(CX + FX * 1.8 / near, abs=0.5)
    assert nly == pytest.approx(CY + FX * 1.7 / near, abs=0.5) and fly == pytest.approx(CY + FX * 1.7 / far, abs=0.5)
    assert info["lane_width_m"] == pytest.approx(3.6)
    assert info["marks"] == ["DASHED_WHITE", "SOLID_WHITE"]


def test_no_ideal_clicks_without_a_map_lane_under_the_car(tmp_path):
    d = _write_log(tmp_path)
    _write_map(d, half_w=1.8)
    log = av2.load_log(d)
    log.pose_p[:, 1] += 50.0  # the car is 50 m to the side of the only lane
    pts, info = av2.ideal_clicks(log, 0)
    assert pts is None and "not in a mapped lane" in info["reason"]


def test_ground_truth_lane_fraction_from_the_map():
    """Ground truth for the lane-relative position: where an ego-frame point sits across the mapped lane the car is
    in (0 = its left boundary, 1 = its right, lanes beyond extrapolate)."""
    d = _write_log(tmp_path := Path(__import__("tempfile").mkdtemp()))
    _write_map(d, half_w=1.8)
    log = av2.load_log(d)
    lane, _ = av2.own_lane(log, 0)
    assert lane is not None
    assert av2.lane_fraction(lane, 20.0, 0.0) == pytest.approx(0.5)
    assert av2.lane_fraction(lane, 20.0, 1.8) == pytest.approx(0.0)
    assert av2.lane_fraction(lane, 20.0, -5.4) == pytest.approx(2.0)
    assert av2.lane_fraction(lane, 500.0, 0.0) is None  # beyond the mapped chain
    del tmp_path
