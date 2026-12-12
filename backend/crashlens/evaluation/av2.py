"""Argoverse 2 Sensor logs for the real-world evaluation: front-centre camera, ego poses, calibration and 3D labels.

Argoverse 2 is licensed CC BY-NC-SA 4.0. Cite: B. Wilson et al., "Argoverse 2: Next Generation Datasets for
Self-Driving Perception and Forecasting", NeurIPS Datasets and Benchmarks 2021. Downloaded by
scripts/av2_download.py into backend/data/av2 (gitignored); never committed. Used only as a held-out test set:
nothing in CrashLens is tuned on it.

Frames are ~20 Hz; the pipeline analyses 10 frames a second, so the truth is produced at t = k / 10 s from the first
frame. Labels (10 Hz, in the vehicle frame at their own time) are moved into the city frame with the ego pose,
interpolated to each analysis time, and moved back into the vehicle frame at that time. "Ego" coordinates follow
CrashLens: right and forward (m) from the camera's ground point, forward along the vehicle's x axis.

Files read per log: sensors/cameras/ring_front_center/<timestamp_ns>.jpg; city_SE3_egovehicle.feather (timestamp_ns,
qw qx qy qz, tx_m ty_m tz_m); calibration/intrinsics.feather (fx_px fy_px cx_px cy_px k1 k2 k3 width_px height_px);
calibration/egovehicle_SE3_sensor.feather (sensor pose in the vehicle frame); annotations.feather (timestamp_ns,
track_uuid, category, length_m width_m height_m, qw qx qy qz, tx_m ty_m tz_m in the vehicle frame).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import json

import cv2
import numpy as np
import pandas as pd

from . import realworld

CAMERA = "ring_front_center"
ANALYSIS_FPS = 10.0
VEHICLE_CATEGORIES = ("REGULAR_VEHICLE", "LARGE_VEHICLE", "BOX_TRUCK", "TRUCK", "TRUCK_CAB", "BUS", "SCHOOL_BUS",
                      "ARTICULATED_BUS")  # fmt: skip
MAX_LABEL_GAP_S = 0.15  # interpolate a label only between sweeps at most this far apart
GROUND_RADIUS_M = 15.0  # vehicles this close give the ground height


def _rot(qw: float, qx: float, qy: float, qz: float) -> np.ndarray:
    return np.array(
        [
            [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
            [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
            [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)],
        ]
    )


@dataclass
class Log:
    name: str
    dir: Path
    frames: list[Path]
    src_fps: float
    t0_ns: int
    t: np.ndarray  # analysis times (s from the first frame)
    size: tuple[int, int]
    fx: float
    K: np.ndarray
    dist: np.ndarray  # OpenCV order (k1, k2, p1, p2, k3)
    R_es: np.ndarray  # camera -> ego rotation
    t_es: np.ndarray  # camera position in the ego frame
    cam_height: float
    ground_z: float
    pose_t: np.ndarray  # ns
    pose_R: np.ndarray  # (n, 3, 3) ego -> city
    pose_p: np.ndarray  # (n, 3)
    ann: pd.DataFrame
    ego_speed: np.ndarray  # per analysis frame, m/s
    yaw: np.ndarray  # per analysis frame, rad

    def pose(self, t_ns: float) -> tuple[np.ndarray, np.ndarray]:
        """Ego -> city at t: position interpolated, rotation from the nearest pose."""
        p = np.array([np.interp(t_ns, self.pose_t, self.pose_p[:, i]) for i in range(3)])
        k = int(np.clip(np.searchsorted(self.pose_t, t_ns), 1, len(self.pose_t) - 1))
        k = k if abs(self.pose_t[k] - t_ns) < abs(self.pose_t[k - 1] - t_ns) else k - 1
        return self.pose_R[k], p


def load_log(d: Path) -> Log:
    frames = sorted((d / "sensors" / "cameras" / CAMERA).glob("*.jpg"), key=lambda p: int(p.stem))
    if not frames:
        raise FileNotFoundError(d)
    ts = np.array([int(p.stem) for p in frames])
    src_fps = (len(ts) - 1) / ((ts[-1] - ts[0]) / 1e9)
    n = int(math.floor(round(len(frames) / src_fps * ANALYSIS_FPS, 6)))
    intr = pd.read_feather(d / "calibration" / "intrinsics.feather").set_index("sensor_name").loc[CAMERA]
    ext = pd.read_feather(d / "calibration" / "egovehicle_SE3_sensor.feather").set_index("sensor_name").loc[CAMERA]
    poses = pd.read_feather(d / "city_SE3_egovehicle.feather").sort_values("timestamp_ns")
    ann = pd.read_feather(d / "annotations.feather")
    veh = ann[ann.category.isin(VEHICLE_CATEGORIES)]
    near = veh[np.hypot(veh.tx_m, veh.ty_m) < GROUND_RADIUS_M]
    pool = near if len(near) else veh
    ground_z = float((pool.tz_m - pool.height_m / 2).median()) if len(pool) else 0.0
    K = np.array([[intr.fx_px, 0, intr.cx_px], [0, intr.fy_px, intr.cy_px], [0, 0, 1.0]])
    log = Log(
        name=d.name,
        dir=d,
        frames=frames,
        src_fps=float(src_fps),
        t0_ns=int(ts[0]),
        t=np.arange(n) / ANALYSIS_FPS,
        size=(int(intr.width_px), int(intr.height_px)),
        fx=float(intr.fx_px),
        K=K,
        dist=np.array([intr.k1, intr.k2, 0.0, 0.0, intr.k3], float),
        R_es=_rot(ext.qw, ext.qx, ext.qy, ext.qz),
        t_es=np.array([ext.tx_m, ext.ty_m, ext.tz_m], float),
        cam_height=float(ext.tz_m - ground_z),
        ground_z=ground_z,
        pose_t=poses.timestamp_ns.to_numpy(np.int64).astype(float),
        pose_R=np.array([_rot(*r) for r in poses[["qw", "qx", "qy", "qz"]].to_numpy()]),
        pose_p=poses[["tx_m", "ty_m", "tz_m"]].to_numpy(float).copy(),
        ann=ann,
        ego_speed=np.zeros(n),
        yaw=np.zeros(n),
    )
    for k in range(n):
        tk = log.t0_ns + log.t[k] * 1e9
        a, b = max(log.pose_t[0], tk - 0.1e9), min(log.pose_t[-1], tk + 0.1e9)
        log.ego_speed[k] = float(np.linalg.norm(log.pose(b)[1][:2] - log.pose(a)[1][:2]) / ((b - a) / 1e9))
        R, _ = log.pose(tk)
        log.yaw[k] = math.atan2(R[1, 0], R[0, 0])
    log.yaw = np.unwrap(log.yaw)
    return log


def _project(log: Log, X_ego: np.ndarray, distorted: bool) -> np.ndarray | None:
    """Ego-frame points -> pixels (None if any is behind the camera)."""
    Xc = (X_ego - log.t_es) @ log.R_es  # R_es^T (X - t), row-wise
    if np.any(Xc[:, 2] <= 0.1):
        return None
    xn, yn = Xc[:, 0] / Xc[:, 2], Xc[:, 1] / Xc[:, 2]
    if distorted:
        k1, k2, _, _, k3 = log.dist
        r2 = xn * xn + yn * yn
        g = 1 + k1 * r2 + k2 * r2 * r2 + k3 * r2**3
        xn, yn = xn * g, yn * g
    return np.c_[log.K[0, 0] * xn + log.K[0, 2], log.K[1, 1] * yn + log.K[1, 2]]


def ground_truth(log: Log, distorted: bool = True) -> dict[str, dict]:
    """Per labelled vehicle, at the analysis frames inside its labelled span: the same fields as
    kitti_tracking.ground_truth_tracks (frames, bbox, occluded, truncated, ego, world, speed, kind)."""
    W, H = log.size
    veh = log.ann[log.ann.category.isin(VEHICLE_CATEGORIES)]
    out: dict[str, dict] = {}
    for tid, g in veh.groupby("track_uuid", sort=True):
        g = g.sort_values("timestamp_ns")
        ts = g.timestamp_ns.to_numpy(float)
        city, yaw_c = [], []
        for r, t in zip(g.itertuples(), ts):
            R, p = log.pose(t)
            city.append(R @ np.array([r.tx_m, r.ty_m, r.tz_m]) + p)
            Rb = R @ _rot(r.qw, r.qx, r.qy, r.qz)
            yaw_c.append(math.atan2(Rb[1, 0], Rb[0, 0]))
        city, yaw_c = np.array(city), np.unwrap(yaw_c)
        L, Wd, Hh = float(g.length_m.median()), float(g.width_m.median()), float(g.height_m.median())

        def at(tk: float, ts=ts, city=city, yaw_c=yaw_c) -> tuple[np.ndarray, float] | None:
            if tk < ts[0] or tk > ts[-1]:
                return None
            if len(ts) > 1:
                j = int(np.clip(np.searchsorted(ts, tk), 1, len(ts) - 1))
                if ts[j] - ts[j - 1] > MAX_LABEL_GAP_S * 1e9:
                    return None
            pos = np.array([np.interp(tk, ts, city[:, i]) for i in range(3)])
            return pos, float(np.interp(tk, ts, yaw_c))

        rows: dict[str, list] = {k: [] for k in ("frames", "bbox", "truncated", "ego", "world", "speed")}
        for k in range(len(log.t)):
            tk = log.t0_ns + log.t[k] * 1e9
            s = at(tk)
            if s is None:
                continue
            pos, byaw = s
            R, p = log.pose(tk)
            c = R.T @ (pos - p)  # box centre in the ego frame at tk
            rel = byaw - math.atan2(R[1, 0], R[0, 0])
            cr, sr = math.cos(rel), math.sin(rel)
            corners = np.array(
                [
                    [c[0] + dx * cr - dy * sr, c[1] + dx * sr + dy * cr, c[2] + dz]
                    for dx in (-L / 2, L / 2)
                    for dy in (-Wd / 2, Wd / 2)
                    for dz in (-Hh / 2, Hh / 2)
                ]
            )
            uv = _project(log, corners, distorted)
            if uv is None:
                continue
            x1, y1, x2, y2 = uv[:, 0].min(), uv[:, 1].min(), uv[:, 0].max(), uv[:, 1].max()
            cx1, cy1, cx2, cy2 = max(0.0, x1), max(0.0, y1), min(W - 1.0, x2), min(H - 1.0, y2)
            if cx2 <= cx1 or cy2 <= cy1:
                continue
            full = (x2 - x1) * (y2 - y1)
            rows["frames"].append(k)
            rows["bbox"].append((cx1, cy1, cx2, cy2))
            rows["truncated"].append(1 - (cx2 - cx1) * (cy2 - cy1) / full if full > 0 else 1.0)
            rows["ego"].append([-(c[1] - log.t_es[1]), c[0] - log.t_es[0]])
            rows["world"].append(pos[:2])
            a, b = at(tk - 0.2e9), at(tk + 0.2e9)
            rows["speed"].append(None if a is None or b is None else float(np.linalg.norm(b[0][:2] - a[0][:2]) / 0.4))
        if rows["frames"]:
            out[str(tid)] = {
                "kind": str(g.category.iloc[0]),
                "frames": np.array(rows["frames"]),
                "bbox": np.array(rows["bbox"]),
                "occluded": np.zeros(len(rows["frames"]), int),  # AV2 has no occlusion label
                "truncated": np.array(rows["truncated"]),
                "ego": np.array(rows["ego"]),
                "world": np.array(rows["world"]),
                "speed": rows["speed"],
            }
    return out


def oracle_calibration(log: Log) -> realworld.Calibration:
    """A level road rectangle ahead of the camera, projected with the true intrinsics and pose (for undistorted
    frames), with the true focal length and camera height."""
    width, near, far = realworld.ORACLE_RECT
    cx, cy, gz = log.t_es[0], log.t_es[1], log.ground_z
    corners = np.array(
        [[cx + near, cy + width / 2, gz], [cx + near, cy - width / 2, gz], [cx + far, cy - width / 2, gz],
         [cx + far, cy + width / 2, gz]]
    )  # fmt: skip
    uv = _project(log, corners, distorted=False)
    assert uv is not None
    return realworld.Calibration(
        "oracle",
        [[float(u), float(v)] for u, v in uv],
        width,
        far - near,
        oracle={"f": log.fx, "cam_height": log.cam_height, "foot": [width / 2, -near]},
    )


def frames(log: Log, undistort: bool = False):
    """The log's frames (BGR), optionally undistorted with the true calibration (same camera matrix)."""
    for p in log.frames:
        img = cv2.imread(str(p))
        yield cv2.undistort(img, log.K, log.dist, None, log.K) if undistort else img


# ------------------------------------------------------------------ ideal clicks from the HD map
IDEAL_EDGE_PX = 34  # the app's corner snapping needs this margin from the picture's sides
IDEAL_FAR_RATIO = 0.45  # as the automatic finder: far pair where the lane looks 0.45x as wide (~2.2x the distance)
IDEAL_CHAIN_M = 80.0  # follow successor segments this far ahead


def _lanes(log: Log) -> list[dict]:
    files = sorted((log.dir / "map").glob("log_map_archive_*.json"))
    if not files:
        return []
    out = []
    for seg in json.loads(files[0].read_text())["lane_segments"].values():
        out.append(
            {
                "id": seg["id"],
                "left": np.array([[q["x"], q["y"], q["z"]] for q in seg["left_lane_boundary"]]),
                "right": np.array([[q["x"], q["y"], q["z"]] for q in seg["right_lane_boundary"]]),
                "marks": [seg.get("left_lane_mark_type"), seg.get("right_lane_mark_type")],
                "successors": seg.get("successors") or [],
                "intersection": bool(seg.get("is_intersection")),
                "type": seg.get("lane_type"),
            }
        )
    return out


def _at_x(poly: np.ndarray, x: float) -> np.ndarray | None:
    """The point of a polyline (ego frame) where it crosses forward distance x (first crossing), by interpolation."""
    for a, b in zip(poly, poly[1:]):
        if (a[0] - x) * (b[0] - x) <= 0 and a[0] != b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return a + t * (b - a)
    return None


def own_lane(log: Log, k: int) -> tuple[tuple[np.ndarray, np.ndarray] | None, dict]:
    """The mapped lane the car is in at frame k, followed straight-on up to IDEAL_CHAIN_M: its left and right
    boundaries as ego-frame polylines (x forward, y left, z up), or None and why."""
    lanes = _lanes(log)
    if not lanes:
        return None, {"reason": "no HD map for this log"}
    tk = log.t0_ns + log.t[k] * 1e9
    R, p = log.pose(tk)
    here = p[:2]
    seg = None
    for ln in lanes:
        if ln["type"] != "VEHICLE":
            continue
        poly = np.r_[ln["left"][:, :2], ln["right"][::-1, :2]].astype(np.float32)
        if cv2.pointPolygonTest(poly, (float(here[0]), float(here[1])), False) >= 0:
            seg = ln
            break
    if seg is None:
        return None, {"reason": "the car is not in a mapped lane at this frame"}
    if seg["intersection"]:
        return None, {"reason": "the car is in an intersection at this frame"}
    by_id = {ln["id"]: ln for ln in lanes}
    left, right, cur, length = [seg["left"]], [seg["right"]], seg, 0.0
    while length < IDEAL_CHAIN_M:  # follow the successor that keeps going straightest
        length += float(np.linalg.norm(cur["left"][-1, :2] - cur["left"][0, :2]))
        nxt = [by_id[i] for i in cur["successors"] if i in by_id and not by_id[i]["intersection"]]
        if not nxt:
            break
        d0 = cur["left"][-1, :2] - cur["left"][0, :2]
        cur = max(nxt, key=lambda n: float(np.dot(d0, n["left"][-1, :2] - n["left"][0, :2])))
        left.append(cur["left"])
        right.append(cur["right"])
    to_ego = lambda P: (P - p) @ R  # noqa: E731 - R^T (P - p) row-wise
    return (to_ego(np.vstack(left)), to_ego(np.vstack(right))), {"segment": seg["id"], "marks": seg.get("marks")}


def lane_fraction(lane: tuple[np.ndarray, np.ndarray], x: float, y: float) -> float | None:
    """Where ego-frame point (x forward, y left) sits across the lane at its forward distance: 0 = left boundary,
    1 = right boundary (beyond: neighbouring lanes, by extrapolation). None outside the mapped chain."""
    a, b = _at_x(lane[0], x), _at_x(lane[1], x)
    if a is None or b is None or abs(a[1] - b[1]) < 0.5:
        return None
    return float((a[1] - y) / (a[1] - b[1]))


def ideal_clicks(log: Log, k: int, hood_row: int | None = None) -> tuple[list | None, dict]:
    """The four corners a perfect user would place on frame k: the boundaries of the mapped lane the car is in,
    projected into the raw (distorted) camera picture at the near and far distances the automatic finder uses."""
    got, info = own_lane(log, k)
    if got is None:
        return None, info
    L, Rb = got
    tk = log.t0_ns + log.t[k] * 1e9
    R, p = log.pose(tk)
    W, H = log.size
    v_max = (hood_row - 4) if hood_row else H - 10

    def pair(d: float):
        a, b = _at_x(L, log.t_es[0] + d), _at_x(Rb, log.t_es[0] + d)
        if a is None or b is None:
            return None
        uv = _project(log, np.array([a, b]), distorted=True)
        if uv is None or not (IDEAL_EDGE_PX < uv[:, 0].min() and uv[:, 0].max() < W - IDEAL_EDGE_PX):
            return None
        if not (0 < uv[:, 1].min() and uv[:, 1].max() < v_max):
            return None
        return uv, abs(a[1] - b[1])

    near = next((d for d in np.arange(3.0, 30.0, 0.25) if pair(d) is not None), None)
    if near is None:
        return None, {"reason": "the lane's lines don't come into view near the camera"}
    far = near / IDEAL_FAR_RATIO
    while far > near + 2 and pair(far) is None:
        far -= 0.5
    if pair(far) is None:
        return None, {"reason": "the lane's lines aren't visible far enough ahead"}
    (n_uv, w_near), (f_uv, _) = pair(near), pair(far)
    pts = [[float(n_uv[0, 0]), float(n_uv[0, 1])], [float(n_uv[1, 0]), float(n_uv[1, 1])],
           [float(f_uv[1, 0]), float(f_uv[1, 1])], [float(f_uv[0, 0]), float(f_uv[0, 1])]]  # fmt: skip
    return pts, {"near_m": float(near), "far_m": float(far), "lane_width_m": round(float(w_near), 3),
                 "marks": info["marks"], "segment": info["segment"]}  # fmt: skip
