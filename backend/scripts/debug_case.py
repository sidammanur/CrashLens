"""Where does the chain from pixels to verdict break for one case?  make debug-case CASE=<id>

Re-runs the case's reconstruction exactly as the pipeline does (same inputs from the case directory, same code),
with read-only taps on the intermediate results, then re-derives facts and the verdict. Writes, into
<case>/debug/ only (backend/data is gitignored; the case's own files are never changed):

  debug.mp4   per analysis frame (10 fps): detections with class / confidence / track and the ground-contact
              point used for projection; the calibration quad, snapped corners and which failed to snap; the
              horizon and the lane's vanishing point; a 1 m ground grid projected back through the homography
              (if it doesn't lie flat on the road, the homography is wrong); the bird's-eye warp with the
              own-motion features of that moment (green = RANSAC inlier, red = outlier); the reconstructed B box
              and frame-0 lane lines projected into the camera; a synthetic render of A's camera view at the same
              t; and speed / heading plots with a cursor.
  speeds.png  the plots alone: A and B speed (raw vs Kalman-smoothed vs what the replay shows) and heading.
  debug.json  every stage's inputs, outputs, confidence and assumptions, plus pass/fail checks in pipeline
              order (the first failing check is the first place to look).

  python scripts/debug_case.py --case 93f4f89d95d1
  python scripts/debug_case.py --sample left-turn     # create a case from a rendered sample, then debug it with
                                                      # its ground truth (samples/<name>/truth.json)
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import cv2  # noqa: E402
import numpy as np  # noqa: E402

from crashlens.pipeline import reconstruct as R  # noqa: E402

MPH = 2.23694  # m/s -> mph
HEIGHTS = {"car": 1.5, "suv": 1.8, "pickup": 1.9, "truck": 2.2, "bus": 3.0, "motorcycle": 1.4}
VEHICLES = ("car", "truck", "bus", "motorcycle")


# ----------------------------------------------------------------------------------------------- geometry
def rect_to_px(H: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """Road-rectangle metres (N,2) -> pixels (N,2) through the inverse homography."""
    p = np.asarray(pts, float).reshape(-1, 2)
    g = np.c_[p, np.ones(len(p))] @ np.linalg.inv(H).T
    with np.errstate(divide="ignore", invalid="ignore"):
        return g[:, :2] / g[:, 2:3]


def on_road_side(H: np.ndarray, w_sign: float, px: np.ndarray) -> np.ndarray:
    """True for pixels on the road side of the horizon (the same test the pipeline uses)."""
    _, w = R.apply_h(H, px)
    return np.isfinite(px).all(axis=1) & (w * w_sign > 0)


def horizon(H: np.ndarray, width: int) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """Image line where the road plane meets infinity (w = 0 in H): two endpoints across the image."""
    a, b, c = H[2]
    if abs(b) < 1e-12:
        return None
    return (0.0, -c / b), (float(width), -(a * width + c) / b)


def vanishing_point(H: np.ndarray) -> tuple[float, float] | None:
    """Where the calibrated lane's direction (the rectangle's long axis) meets the horizon."""
    v = np.linalg.inv(H) @ np.array([0.0, 1.0, 0.0])
    return None if abs(v[2]) < 1e-12 else (float(v[0] / v[2]), float(v[1] / v[2]))


def grid_lines(H: np.ndarray, w_sign: float, x_span=(-8.0, 12.0), y_span=(0.0, 60.0), step=1.0):
    """1 m ground grid in rectangle metres, as image polylines (only the parts on the road side of the horizon).
    Returns [(polyline (N,2) int32, is_5m_line)]."""
    out = []
    ys = np.arange(y_span[0], y_span[1] + 1e-9, 0.25)
    xs = np.arange(x_span[0], x_span[1] + 1e-9, 0.25)
    for x in np.arange(x_span[0], x_span[1] + 1e-9, step):
        px = rect_to_px(H, np.c_[np.full_like(ys, x), ys])
        out.append((px[on_road_side(H, w_sign, px)], abs(x % 5) < 1e-6))
    for y in np.arange(y_span[0], y_span[1] + 1e-9, step):
        px = rect_to_px(H, np.c_[xs, np.full_like(xs, y)])
        out.append((px[on_road_side(H, w_sign, px)], abs(y % 5) < 1e-6))
    return [(p.astype(np.int32), thick) for p, thick in out if len(p) > 1]


def camera_pose(cam) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """(K, R, C) of the pipeline's camera model: principal point at the image centre (as solve_camera assumes),
    pose in rectangle metres with z up."""
    cx, cy = cam.width / 2, cam.height / 2
    pose = R._pose_from_h(cam.H, cam.f, cx, cy)
    if pose is None:
        return None
    K = np.array([[cam.f, 0, cx], [0, cam.f, cy], [0, 0, 1.0]])
    return K, pose[0], pose[1]


def project3d(KRC, P: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rectangle-metre 3D points (N,3) -> pixels (N,2) and a mask of points in front of the camera."""
    K, Rm, C = KRC
    Xc = (np.asarray(P, float) - C) @ Rm.T
    front = Xc[:, 2] > 0.1
    with np.errstate(divide="ignore", invalid="ignore"):
        px = (Xc @ K.T)[:, :2] / Xc[:, 2:3]
    return px, front


def world_to_ego(pose: np.ndarray, P: np.ndarray) -> np.ndarray:
    """Reconstruction world (x right / y forward at frame 0, metres) -> camera-car frame at `pose` (x right, y fwd)."""
    x, y, psi = pose
    f_u, r_u = np.array([math.cos(psi), math.sin(psi)]), np.array([math.sin(psi), -math.cos(psi)])
    rel = np.atleast_2d(P) - np.array([x, y])
    return np.c_[rel @ r_u, rel @ f_u]


def ego_to_rect(cam, e: np.ndarray) -> np.ndarray:
    e = np.atleast_2d(e)
    return cam.foot + e[:, :1] * cam.right + e[:, 1:2] * cam.fwd


def cuboid(cx: float, cy: float, heading: float, L: float, W: float, h: float) -> np.ndarray:
    """8 corners (rectangle metres, z up) of a vehicle box centred at (cx, cy) with the given heading."""
    f, r = np.array([math.cos(heading), math.sin(heading)]), np.array([-math.sin(heading), math.cos(heading)])
    base = [np.array([cx, cy]) + sx * L / 2 * f + sy * W / 2 * r for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    return np.array([[*p, z] for z in (0.0, h) for p in base])


# ----------------------------------------------------------------------------------------------- taps
class Taps:
    """Wrap the reconstruction module's functions to record what they were given and what they returned.
    Nothing is changed: every wrapper returns the original result."""

    def __init__(self) -> None:
        self.d: dict = {"windows": [], "kalman": [], "measure_other": []}
        self._saved: list = []
        self._aff = None
        self._in_video = False

    def _wrap(self, mod, name, wrapper) -> None:
        orig = getattr(mod, name)
        self._saved.append((mod, name, orig))
        setattr(mod, name, wrapper(orig))

    def install(self) -> None:
        d = self.d

        def snap(orig):
            def w(gray, points, *a, **k):
                out = orig(gray, points, *a, **k)
                d["snap"] = {"gray": gray, "clicked": [list(map(float, p)) for p in points], "result": out}
                return out

            return w

        def solve(orig):
            def w(H, width, height, *a, **k):
                cam = orig(H, width, height, *a, **k)
                d["cam"] = cam
                return cam

            return w

        def aff(orig):
            def w(a, b, *args, **kw):
                M, inl = orig(a, b, *args, **kw)
                self._aff = (np.array(a), np.array(b), None if inl is None else inl.ravel().astype(bool))
                return M, inl

            return w

        def win(orig):
            def w(frames, cam, *a, **k):
                self._aff = None
                st = orig(frames, cam, *a, **k)
                d["windows"].append(
                    {
                        "method": "features",
                        "ok": bool(st.ok),
                        "inliers": int(st.inliers),
                        "d": st.d.tolist(),
                        "dtheta": float(st.dtheta),
                        "n_frames": len(frames),
                        "pts": self._aff,
                        "fallback": None,
                    }
                )
                return st

            return w

        def step(orig):
            def w(g0, g1, cam, bev, *a, **k):
                st = orig(g0, g1, cam, bev, *a, **k)
                rec = {
                    "method": "birds-eye ECC",
                    "ok": bool(st.ok),
                    "ecc_x100": int(st.inliers),
                    "fwd_ok": bool(st.fwd_ok),
                    "d": st.d.tolist(),
                }
                if self._in_video and d["windows"]:
                    d["windows"][-1]["fallback"] = rec
                else:
                    d.setdefault("frame_steps", []).append(rec)
                return st

            return w

        def video(orig):
            def w(*a, **k):
                self._in_video = True
                try:
                    out = orig(*a, **k)
                finally:
                    self._in_video = False
                d["ego_from_video"] = None if out is None else {"good": out[1], "total": out[2]}
                return out

            return w

        def lscan(orig):
            def w(*a, **k):
                sp, cf = orig(*a, **k)
                d["line_scan"] = {"m_per_frame": sp, "conf": cf}
                return sp, cf

            return w

        def integ(orig):
            def w(steps, fps, *a, **k):
                poses, ok = orig(steps, fps, *a, **k)
                d["integrate"] = {
                    "fps": fps,
                    "good": ok,
                    "n": len(steps),
                    "poses": np.array(poses),
                    "input_fwd_m": np.array([st.d[1] if st.ok and st.fwd_ok else np.nan for st in steps]),
                }
                return poses, ok

            return w

        def meas(orig):
            def w(boxes, cam, poses, n, size, *a, **k):
                z, sig = orig(boxes, cam, poses, n, size, *a, **k)
                d["measure_other"].append({"z": z, "sig": sig, "poses": np.array(poses), "size": size})
                return z, sig

            return w

        def kal(orig):
            def w(t, z, sig, *a, **k):
                st, ps = orig(t, z, sig, *a, **k)
                accel_std = a[0] if a else k.get("accel_std")
                d["kalman"].append(
                    {"t": np.array(t), "z": z, "sig": sig, "accel_std": accel_std, "states": st, "psig": ps}
                )
                return st, ps

            return w

        def impact(orig):
            def w(*a, **k):
                out = orig(*a, **k)
                d["find_impact"] = {"t": out[0], "gap_m": out[1]}
                return out

            return w

        def pick(orig):
            def w(dets, tap, *a, **k):
                tr = orig(dets, tap, *a, **k)
                impact_frame = a[0] if a else k.get("impact_frame")
                d["pick"] = {"track": tr, "tap": tap, "impact_frame": impact_frame}
                return tr

            return w

        self._wrap(R, "snap_corners", snap)
        self._wrap(R, "solve_camera", solve)
        self._wrap(cv2, "estimateAffinePartial2D", aff)
        self._wrap(R, "ego_window_features", win)
        self._wrap(R, "ego_step", step)
        self._wrap(R, "ego_from_video", video)
        self._wrap(R, "line_scan_speeds", lscan)
        self._wrap(R, "integrate_ego", integ)
        self._wrap(R, "measure_other", meas)
        self._wrap(R, "kalman_smooth", kal)
        self._wrap(R, "find_impact", impact)
        self._wrap(R, "pick_other_track", pick)

    def remove(self) -> None:
        for mod, name, orig in reversed(self._saved):
            setattr(mod, name, orig)
        self._saved.clear()


# ----------------------------------------------------------------------------------------------- analyses
def corner_report(gray: np.ndarray, clicked, snapped, win: int = 8) -> list[dict]:
    """Per corner: did it snap to paint, and if not, why (the same tests snap_corners applies)."""
    names = ("near-left", "near-right", "far-right", "far-left")
    h, w = gray.shape[:2]
    g = gray.astype(np.float32)
    out = []
    for name, (u, v), (u2, v2) in zip(names, clicked, snapped):
        moved = (abs(u2 - u) > 1e-6) or (abs(v2 - v) > 1e-6)
        ui, vi = int(round(u)), int(round(v))
        rec = {
            "corner": name,
            "clicked": [round(u, 1), round(v, 1)],
            "snapped": [round(u2, 1), round(v2, 1)],
            "moved": moved,
        }
        if not (4 * win < ui < w - 4 * win and win + 2 < vi < h - win - 2):
            rec["reason"] = "too close to the image edge to search"
        else:
            row = g[vi - 1 : vi + 2, ui - win : ui + win + 1].mean(axis=0)
            base = float(np.median(g[vi - 1 : vi + 2, ui - 4 * win : ui + 4 * win + 1]))
            contrast = float(row.max()) - base
            rec["paint_contrast"] = round(contrast, 1)
            if not moved:
                rec["reason"] = (
                    f"no bright paint within {win} px of the click (contrast {contrast:.0f} < 25)"
                    if contrast < 25
                    else f"paint found but the refined position was more than {win} px away, so the click was kept"
                )
        out.append(rec)
    return out


def focal_candidates(H: np.ndarray, width: int, height: int) -> list[dict]:
    """The focal lengths solve_camera derives from H (principal point at the image centre), each with the camera
    height it implies and whether solve_camera accepts it (0.2-3.0 x width, height 0.9-3.0 m)."""
    cx, cy = width / 2, height / 2
    M = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]]) @ np.linalg.inv(H)
    m1, m2 = M[:, 0], M[:, 1]
    out = []
    for label, num, den in (
        ("orthogonality", -(m1[0] * m2[0] + m1[1] * m2[1]), m1[2] * m2[2]),
        ("equal-norm", m2[0] ** 2 + m2[1] ** 2 - m1[0] ** 2 - m1[1] ** 2, m1[2] ** 2 - m2[2] ** 2),
    ):
        if abs(den) < 1e-15 or num / den <= 0:
            out.append({"constraint": label, "f_px": None, "why_rejected": "no real solution (f² ≤ 0)"})
            continue
        f = math.sqrt(num / den)
        pose = R._pose_from_h(H, f, cx, cy)
        hcam = None if pose is None else float(pose[1][2])
        ok_f, ok_h = 0.2 * width < f < 3.0 * width, hcam is not None and 0.9 < hcam < 3.0
        hfov = math.degrees(2 * math.atan(width / 2 / f))
        out.append(
            {
                "constraint": label,
                "f_px": round(f, 1),
                "hfov_deg_over_frame_width": round(hfov, 1),
                "camera_height_m": None if hcam is None else round(hcam, 2),
                "accepted": ok_f and ok_h,
                "why_rejected": None
                if ok_f and ok_h
                else ("f outside 0.2-3.0 x image width" if not ok_f else "implied camera height outside 0.9-3.0 m"),
            }
        )
    return out


def frame_timestamps(path: Path) -> list[float]:
    """Container timestamp of every frame (OpenCV CAP_PROP_POS_MSEC after each grab; ffprobe isn't installed)."""
    cap = cv2.VideoCapture(str(path))
    ts = []
    try:
        while cap.grab():
            ts.append(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
    finally:
        cap.release()
    return ts


def time_base_report(path: Path | None, fps: float, src_times: list[float]) -> dict:
    if path is None:
        return {"checked": False, "why": "original video not found"}
    ts = frame_timestamps(path)
    if len(ts) < 2:
        return {"checked": False, "why": "no timestamps readable"}
    dt = np.diff(ts)
    idx = [min(len(ts) - 1, max(0, round(t * fps))) for t in src_times]
    pick_err = [ts[i] - t for i, t in zip(idx, src_times)]
    idx_err = [ts[k] - k / fps for k in range(len(ts))]
    return {
        "checked": True,
        "method": "OpenCV CAP_PROP_POS_MSEC per frame",
        "frames": len(ts),
        "container_fps": round(fps, 4),
        "frame_dt_s": {
            "min": round(float(dt.min()), 5),
            "median": round(float(np.median(dt)), 5),
            "max": round(float(dt.max()), 5),
        },
        "variable_frame_rate": bool(dt.max() - dt.min() > 0.25 / fps),
        "pipeline_time_base": "frame index / container fps (video.extract: round(t * fps))",
        "max_abs_err_index_vs_pts_s": round(float(np.max(np.abs(idx_err))), 4),
        "max_abs_err_picked_frames_s": round(float(np.max(np.abs(pick_err))), 4),
    }


def speeds_from_positions(t: np.ndarray, z: list) -> tuple[np.ndarray, np.ndarray]:
    """Raw speed and heading between consecutive measured positions (NaN where a frame has no measurement)."""
    sp = np.full(len(t), np.nan)
    hd = np.full(len(t), np.nan)
    last = None
    for i, p in enumerate(z):
        if p is None:
            continue
        if last is not None:
            j, q = last
            dd = np.asarray(p) - np.asarray(q)
            sp[i] = float(np.linalg.norm(dd)) / (t[i] - t[j])
            hd[i] = math.atan2(dd[1], dd[0])
        last = (i, p)
    return sp, hd


def interp_truth(track: list[dict], tt: np.ndarray, key: str) -> np.ndarray:
    ts = np.array([p["t"] for p in track])
    return np.interp(tt, ts, [p[key] for p in track])


# ----------------------------------------------------------------------------------------------- rendering
KIND_COLOR = {"measured": (255, 0, 255), "interpolated": (0, 220, 255), "assumed": (150, 150, 150)}  # BGR


def kind_at(track, tq: float) -> str:
    """Sample type of the scene track at time tq (the sample at or before it); 'measured' for older scenes."""
    ts = [p.t for p in track]
    k = max(0, int(np.searchsorted(ts, tq + 1e-6)) - 1)
    return getattr(track[k], "kind", None) or "measured"


def draw_frame(img, i, ctx) -> np.ndarray:
    cam, dets = ctx["cam"], ctx["dets"]
    out = img.copy()
    over = out.copy()
    for poly, thick in ctx["grid"]:
        cv2.polylines(over, [poly], False, (255, 255, 255), 2 if thick else 1, cv2.LINE_AA)
    out = cv2.addWeighted(over, 0.45, out, 0.55, 0)
    if ctx["horizon"]:
        (x0, y0), (x1, y1) = ctx["horizon"]
        if np.isfinite([y0, y1]).all() and abs(y0) < 1e5 and abs(y1) < 1e5:
            cv2.line(out, (int(x0), int(y0)), (int(x1), int(y1)), (255, 255, 0), 1, cv2.LINE_AA)
            cv2.putText(out, "horizon (from H)", (8, int(y0) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1)
    if ctx["vp"] and np.isfinite(ctx["vp"]).all() and max(map(abs, ctx["vp"])) < 1e5:
        cv2.drawMarker(out, (int(ctx["vp"][0]), int(ctx["vp"][1])), (255, 255, 0), cv2.MARKER_CROSS, 18, 2)
    cv2.drawMarker(out, (cam.width // 2, cam.height // 2), (0, 165, 255), cv2.MARKER_TILTED_CROSS, 14, 1)
    cv2.putText(
        out,
        "assumed optical centre",
        (cam.width // 2 + 8, cam.height // 2 - 6),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.4,
        (0, 165, 255),
        1,
    )
    q = np.array(ctx["clicked"], np.int32)
    cv2.polylines(out, [q], True, (0, 255, 255), 1, cv2.LINE_AA)
    for c in ctx["corners"]:
        u, v = c["snapped"]
        col = (0, 255, 0) if c["moved"] else (0, 0, 255)
        cv2.circle(out, (int(u), int(v)), 5, col, 2)
        cv2.putText(
            out,
            c["corner"] + ("" if c["moved"] else " NOT SNAPPED"),
            (int(u) + 6, int(v) + 14),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            col,
            1,
        )
    for o in dets.frames[i].objects if i < len(dets.frames) else []:
        x1, y1, x2, y2 = (int(c) for c in o.bbox)
        is_b = o.track == ctx["other"]
        col = (0, 0, 255) if is_b else ((0, 200, 255) if o.cls in VEHICLES else (180, 180, 180))
        cv2.rectangle(out, (x1, y1), (x2, y2), col, 2 if is_b else 1)
        cv2.putText(
            out,
            f"{'B ' if is_b else ''}{o.cls} {o.conf:.2f} #{o.track}",
            (x1, max(12, y1 - 4)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            col,
            1,
        )
        if o.cls in VEHICLES:
            cv2.circle(out, ((x1 + x2) // 2, y2), 3, col, -1)
    for poly in ctx["lane_px"][i]:
        cv2.polylines(out, [poly], False, (255, 0, 255), 2, cv2.LINE_AA)
    for p0, p1, inl in ctx["feat_px"][i]:  # own-motion features: start -> end of the 0.2 s window, in the image
        for k, (p, q) in enumerate(zip(p0, p1)):
            if not (np.isfinite(p).all() and np.isfinite(q).all()):
                continue
            col = (0, 255, 0) if inl is not None and k < len(inl) and inl[k] else (0, 0, 255)
            cv2.line(out, tuple(map(int, p)), tuple(map(int, q)), col, 1)
            cv2.circle(out, tuple(map(int, q)), 2, col, -1)
    box = ctx["b_box_px"][i]
    if box is not None:
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)):
            cv2.line(
                out, tuple(map(int, box[a])), tuple(map(int, box[b])), KIND_COLOR[ctx["b_kind"][i]], 1, cv2.LINE_AA
            )
    if ctx["hood_row"] is not None:
        cv2.line(out, (0, ctx["hood_row"]), (cam.width, ctx["hood_row"]), (128, 128, 255), 1)
    s = ctx["series"]
    txt = [
        f"t={s['t'][i]:.1f} s (clip)  src={ctx['src_t'][i]:.2f} s  impact {ctx['impact_t']:.1f} s",
        f"A Kalman {s['a_smooth'][i] * MPH:.0f} mph  raw {s['a_raw'][i] * MPH:.0f} mph  replay label "
        f"{s['a_scene'][i] * MPH:.0f} mph",
        f"B Kalman {s['b_smooth'][i] * MPH:.0f} mph  B {s['b_ego_y'][i]:.1f} m ahead, {s['b_ego_x'][i]:.1f} m right",
        f"samples: A {ctx['a_kind'][i]}, B {ctx['b_kind'][i]}  (B box: magenta measured, yellow interpolated, grey "
        "assumed)",
        "magenta = reconstruction projected back; white grid = 1 m on the road plane",
    ]
    for k, line in enumerate(txt):
        cv2.putText(out, line, (8, cam.height - 88 + 18 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
        cv2.putText(out, line, (8, cam.height - 88 + 18 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return out


def synthetic_view(i, ctx, size=(640, 360)) -> np.ndarray:
    """What A's camera should see if the reconstruction were right: road plane, lane lines, B's box."""
    cam = ctx["cam"]
    s = size[0] / cam.width
    img = np.full((size[1], size[0], 3), (40, 40, 40), np.uint8)
    if ctx["horizon"]:
        (x0, y0), (x1, y1) = ctx["horizon"]
        if np.isfinite([y0, y1]).all() and abs(y0) < 1e5 and abs(y1) < 1e5:
            sky = np.array([[0, 0], [size[0], 0], [size[0], int(y1 * s)], [0, int(y0 * s)]], np.int32)
            cv2.fillPoly(img, [sky], (120, 90, 60))
    for poly in ctx["lane_px"][i]:
        cv2.polylines(img, [(poly * s).astype(np.int32)], False, (230, 230, 230), 2, cv2.LINE_AA)
    box = ctx["b_box_px"][i]
    if box is not None:
        hull = cv2.convexHull((box * s).astype(np.int32))
        cv2.fillConvexPoly(img, hull, (60, 60, 220))
        cv2.polylines(img, [hull], True, (255, 255, 255), 1)
    cv2.putText(img, "A's camera, reconstructed (same t)", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return img


def birdseye(i, ctx, size=(640, 360)) -> np.ndarray:
    """Bird's-eye warp of the frame with the own-motion features of the window covering this time."""
    bev = ctx["bev"]
    img = bev.warp(ctx["frames"][i])
    for e0, e1, inl in ctx["feat_at"][i]:
        for k, (p, q) in enumerate(zip(e0, e1)):
            col = (0, 255, 0) if inl is not None and k < len(inl) and inl[k] else (0, 0, 255)
            pa = (int((p[0] - bev.x0) / R.BEV_RES), int((R.BEV_Y[1] - p[1]) / R.BEV_RES))
            pb = (int((q[0] - bev.x0) / R.BEV_RES), int((R.BEV_Y[1] - q[1]) / R.BEV_RES))
            cv2.line(img, pa, pb, col, 1)
            cv2.circle(img, pb, 2, col, -1)
    h, w = img.shape[:2]
    k = min(size[0] / w, (size[1] - 20) / h)
    img = cv2.resize(img, (max(1, int(w * k)), max(1, int(h * k))))
    canvas = np.zeros((size[1], size[0], 3), np.uint8)
    canvas[: img.shape[0], : img.shape[1]] = img
    cv2.putText(
        canvas,
        f"bird's-eye {R.BEV_Y[0]:.0f}-{R.BEV_Y[1]:.0f} m ahead; features green=inlier red=outlier",
        (8, size[1] - 6),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.42,
        (255, 255, 255),
        1,
    )
    return canvas


def plots(series: dict, impact_t: float, path: Path, truth: dict | None, size=(1920, 420)):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = series["t"]
    fig, axes = plt.subplots(1, 3, figsize=(size[0] / 100, size[1] / 100), dpi=100)
    ax = axes[0]
    ax.plot(series["ls_t"], series["ls_mph"], ".", ms=2, color="0.6", label="A line-scan (conf ≥ 0.5)")
    ax.plot(series["win_t"], series["win_mph"], "s", ms=3, color="tab:cyan", label="A feature windows")
    ax.plot(t, series["a_raw"] * MPH, "o", ms=3, color="tab:blue", alpha=0.5, label="A raw (10 fps poses)")
    ax.plot(t, series["a_smooth"] * MPH, "-", color="tab:blue", label="A Kalman")
    ax.plot(t, series["a_scene"] * MPH, "--", color="navy", label="A replay label")
    if truth is not None:
        ax.plot(t, truth["a"] * MPH, "-", color="k", lw=2, alpha=0.4, label="A truth")
    if series.get("ocr_t") is not None and len(series["ocr_t"]):
        ax.plot(series["ocr_t"], series["ocr_mph"], "D", ms=5, color="tab:orange", label="A dashcam overlay (OCR)")
    ax.set_title("Camera car A speed (mph = m/s × 2.237)")
    ax2 = axes[1]
    ax2.plot(t, series["b_raw"] * MPH, "o", ms=3, color="tab:red", alpha=0.5, label="B raw (box-to-box)")
    ax2.plot(t, series["b_smooth"] * MPH, "-", color="tab:red", label="B Kalman")
    ax2.plot(t, series["b_scene"] * MPH, "--", color="darkred", label="B replay label")
    if truth is not None:
        ax2.plot(t, truth["b"] * MPH, "-", color="k", lw=2, alpha=0.4, label="B truth")
    ax2.set_title("Other vehicle B speed (mph)")
    ax3 = axes[2]
    ax3.plot(t, np.degrees(series["a_head"]), "-", color="tab:blue", label="A heading (Kalman)")
    ax3.plot(t, np.degrees(series["b_head_raw"]), "o", ms=3, color="tab:red", alpha=0.5, label="B heading raw")
    ax3.plot(t, np.degrees(series["b_head"]), "-", color="tab:red", label="B heading (Kalman)")
    ax3.set_title("Heading (deg; 90 = A's starting direction)")
    for a in axes:
        a.axvline(impact_t, color="k", ls=":", lw=1)
        a.set_xlabel("clip time (s)")
        a.grid(alpha=0.3)
        a.legend(fontsize=7, loc="best")
    axes[0].set_ylim(bottom=0)
    axes[1].set_ylim(bottom=0)
    fig.tight_layout()
    fig.savefig(path)
    fig.canvas.draw()
    img = cv2.cvtColor(np.asarray(fig.canvas.buffer_rgba()), cv2.COLOR_RGBA2BGR)
    xs = [[a.transData.transform((tt, 0))[0] for tt in t] for a in axes]
    top = [img.shape[0] - a.transAxes.transform((0, 1))[1] for a in axes]
    bot = [img.shape[0] - a.transAxes.transform((0, 0))[1] for a in axes]
    plt.close(fig)
    return img, xs, top, bot


# ----------------------------------------------------------------------------------------------- main
def debug_case(case_dir: Path, truth_path: Path | None = None) -> Path:
    from crashlens.fault.engine import evaluate as fault_evaluate
    from crashlens.fault.rules import load_rules
    from crashlens.pipeline import facts as facts_stage
    from crashlens.pipeline import run as run_stage
    from crashlens.schemas import (
        Calibration,
        CaseMeta,
        Detections,
        FramesManifest,
        ImpactInfo,
        ReconReport,
        Scene,
        VideoInfo,
    )

    meta = CaseMeta.model_validate_json((case_dir / "case.json").read_text())
    vinfo = VideoInfo.model_validate_json((case_dir / "video.json").read_text())
    impact = ImpactInfo.model_validate_json((case_dir / "impact.json").read_text())
    calib = Calibration.model_validate_json((case_dir / "calibration.json").read_text())
    manifest = FramesManifest.model_validate_json((case_dir / "frames.json").read_text())
    dets = Detections.model_validate_json((case_dir / "detections.json").read_text())
    stored_recon = json.loads((case_dir / "recon.json").read_text()) if (case_dir / "recon.json").is_file() else None
    frame_paths = [case_dir / manifest.dir / f.file for f in manifest.frames]
    video_path = run_stage._original(case_dir)
    static_mask = run_stage._load_mask(case_dir)
    out_dir = case_dir / "debug"
    out_dir.mkdir(exist_ok=True)

    taps = Taps()
    taps.install()
    error = None
    try:
        rec = R.reconstruct(
            case_id=meta.case_id,
            sha=meta.evidence_sha256,
            location_type=meta.location_type,
            fps=manifest.fps,
            clip_start_s=manifest.clip_start_s,
            impact_t_clip=manifest.impact_t_clip,
            frame_paths=frame_paths,
            dets=dets,
            points=calib.points,
            width_m=calib.width_m,
            length_m=calib.length_m,
            tap=(calib.other.frame, calib.other.u, calib.other.v) if calib.other else None,
            calib_frame=calib.frame,
            static_mask=static_mask,
            length_assumed=calib.mode == "width_only",
            hfov_deg=calib.hfov_deg,
            video_path=video_path,
            src_fps=manifest.source_fps,
            crop=None
            if impact.road_view is None
            else (impact.road_view.x, impact.road_view.y, impact.road_view.w, impact.road_view.h),
            left_line=calib.left_line,
            vehicle_type=meta.vehicle_type,
        )
    except R.ReconstructionError as e:
        rec, error = None, str(e)
    finally:
        taps.remove()
    d = taps.d
    if rec is None:
        (out_dir / "debug.json").write_text(json.dumps({"case": meta.case_id, "reconstruction_error": error}, indent=2))
        print(f"reconstruction failed: {error}")
        return out_dir / "debug.json"

    scene = Scene.model_validate(rec.scene)
    report = ReconReport.model_validate(rec.report)
    ov = _overlay(case_dir, manifest, meta.evidence_sha256)  # cached overlay.json, else OCR in memory (case untouched)
    report = ReconReport.model_validate(run_stage.apply_overlay_check(report.model_dump(), scene.model_dump(), ov))
    facts = facts_stage.extract(scene.model_dump(), meta, report.model_dump(), rec.light_states, overlay=ov)
    verdict = fault_evaluate(facts, load_rules(), meta.user_vehicle)

    cam = d["cam"]
    n = len(frame_paths)
    fps = manifest.fps
    t = np.arange(n) / fps
    clicked = d["snap"]["clicked"]
    corners = corner_report(d["snap"]["gray"], clicked, d["snap"]["result"][0])
    a_k, b_k = d["kalman"][0], d["kalman"][-1]
    poses = d["measure_other"][-1]["poses"]
    size_b = d["measure_other"][-1]["size"]
    z_b, sig_b = d["measure_other"][-1]["z"], d["measure_other"][-1]["sig"]
    a_head = R.headings(a_k["states"])
    b_head = R.headings(b_k["states"])
    other = d["pick"]["track"]
    other_cls = report.other_cls
    impact_t = manifest.impact_t_clip
    imp_frame = int(round(impact_t * fps))

    # series for plots and overlays (m/s, radians, clip seconds)
    a_raw, _ = speeds_from_positions(t, a_k["z"])
    b_raw, b_head_raw = speeds_from_positions(t, z_b)
    ta = np.array([p.t for p in scene.vehicles[0].track])
    tb_ = np.array([p.t for p in scene.vehicles[1].track])
    b_ego = np.array([world_to_ego(poses[i], b_k["states"][i, :2])[0] for i in range(n)])
    src_fps = manifest.source_fps or vinfo.fps
    K = max(2, int(round(0.2 * src_fps)))
    ls = d.get("line_scan")
    ls_t = np.arange(len(ls["m_per_frame"])) / src_fps if ls else np.array([])
    ls_mph = np.where(ls["conf"] >= 0.5, ls["m_per_frame"] * src_fps * MPH, np.nan) if ls else np.array([])
    win_t = np.array([(j + 0.5) * K / src_fps for j in range(len(d["windows"]))])
    win_mph = np.array(
        [
            math.hypot(*w_["d"]) / (w_["n_frames"] - 1) * src_fps * MPH if w_["ok"] and w_["n_frames"] > 1 else np.nan
            for w_ in d["windows"]
        ]
    )
    series = {
        "t": t,
        "a_raw": a_raw,
        "a_smooth": np.hypot(a_k["states"][:, 2], a_k["states"][:, 3]),
        "a_scene": np.interp(t, ta, [p.speed for p in scene.vehicles[0].track]),
        "b_raw": b_raw,
        "b_smooth": np.hypot(b_k["states"][:, 2], b_k["states"][:, 3]),
        "b_scene": np.interp(t, tb_, [p.speed for p in scene.vehicles[1].track]),
        "a_head": a_head,
        "b_head": b_head,
        "b_head_raw": b_head_raw,
        "b_ego_x": b_ego[:, 0],
        "b_ego_y": b_ego[:, 1],
        "ls_t": ls_t,
        "ls_mph": ls_mph,
        "win_t": win_t,
        "win_mph": win_mph,
    }
    truth = None
    if truth_path is not None:
        tr = json.loads(truth_path.read_text())
        tt = t + manifest.clip_start_s
        truth = {
            "a": interp_truth(tr["vehicles"][0]["track"], tt, "speed"),
            "b": interp_truth(tr["vehicles"][1]["track"], tt, "speed"),
        }

    # the reconstruction projected back into the camera at every frame
    KRC = camera_pose(cam)
    lane_x0 = [x - cam.foot[0] for x in (-calib.width_m, 0.0, calib.width_m, 2 * calib.width_m)]
    ys_w = np.arange(-20, 220, 1.0)
    lane_px, b_box_px = [], []
    for i in range(n):
        polys = []
        for x in lane_x0:
            e = world_to_ego(poses[i], np.c_[np.full_like(ys_w, x), ys_w])
            e = e[(e[:, 1] > 1.0) & (e[:, 1] < 120)]
            if len(e) > 1:
                px = rect_to_px(cam.H, ego_to_rect(cam, e))
                px = px[on_road_side(cam.H, cam.w_sign, px)]
                if len(px) > 1:
                    polys.append(px.astype(np.int32))
        lane_px.append(polys)
        box = None
        if KRC is not None:
            e = world_to_ego(poses[i], b_k["states"][i, :2])[0]
            if e[1] > 1.0:
                c = ego_to_rect(cam, e)[0]
                hd = float(b_head[i] - poses[i][2] + math.pi / 2)  # heading in A's frame (= rectangle frame)
                pts, front = project3d(KRC, cuboid(c[0], c[1], hd, size_b[0], size_b[1], HEIGHTS.get(other_cls, 1.5)))
                if front.all() and np.isfinite(pts).all() and np.abs(pts).max() < 1e5:
                    box = pts.astype(np.int32)
        b_box_px.append(box)

    feat_at = []  # own-motion features of the window covering each analysis frame
    for i in range(n):
        j = min(len(d["windows"]) - 1, int(t[i] * src_fps // K)) if d["windows"] else -1
        w_ = d["windows"][j] if j >= 0 else None
        feat_at.append([w_["pts"]] if w_ and w_["pts"] is not None else [])

    def ego_px(e):  # ego metres -> full-resolution pixels (the features were fitted in ego metres)
        return rect_to_px(cam.H, ego_to_rect(cam, np.asarray(e, float).reshape(-1, 2)))

    feat_px = [[(ego_px(e0), ego_px(e1), inl) for (e0, e1, inl) in fa] for fa in feat_at]
    frames = [cv2.imread(str(p)) for p in frame_paths]
    bev = R.make_bev(cam, R.lane_lateral_range(cam, calib.width_m, calib.length_m))
    ctx = {
        "cam": cam,
        "dets": dets,
        "grid": grid_lines(cam.H, cam.w_sign),
        "horizon": horizon(cam.H, cam.width),
        "vp": vanishing_point(cam.H),
        "clicked": clicked,
        "corners": corners,
        "other": other,
        "lane_px": lane_px,
        "b_box_px": b_box_px,
        "hood_row": dets.hood_row,
        "series": series,
        "src_t": [f.src_t for f in manifest.frames],
        "impact_t": impact_t,
        "bev": bev,
        "frames": frames,
        "feat_at": feat_at,
        "feat_px": feat_px,
        "a_kind": [kind_at(scene.vehicles[0].track, float(x)) for x in t],
        "b_kind": [kind_at(scene.vehicles[1].track, float(x)) for x in t],
    }
    ocr_pts = [(x["t"], x["speed_mph"]) for x in ov.get("samples", []) if x["speed_mph"] is not None]
    series["ocr_t"] = np.array([a for a, _ in ocr_pts])
    series["ocr_mph"] = np.array([b for _, b in ocr_pts])
    plot_img, xs, top, bot = plots(series, impact_t, out_dir / "speeds.png", truth)

    W1 = cam.width + 640
    ph = int(round(plot_img.shape[0] * W1 / plot_img.shape[1]))
    sy = ph / plot_img.shape[0]
    plot_img = cv2.resize(plot_img, (W1, ph))
    sx = W1 / 1920
    Hc = max(cam.height, 720)
    vw = cv2.VideoWriter(str(out_dir / "debug.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), fps, (W1, Hc + ph))
    for i in range(n):
        canvas = np.zeros((Hc + ph, W1, 3), np.uint8)
        canvas[: cam.height, : cam.width] = draw_frame(frames[i], i, ctx)
        canvas[:360, cam.width :] = synthetic_view(i, ctx)
        canvas[360:720, cam.width :] = birdseye(i, ctx)
        pl = plot_img.copy()
        for k in range(3):
            x = int(xs[k][i] * sx)
            cv2.line(pl, (x, int(top[k] * sy)), (x, int(bot[k] * sy)), (0, 0, 0), 1)
        canvas[Hc:, :] = pl
        vw.write(canvas)
    vw.release()

    # ------------------------------------------------------------------ debug.json
    focal = focal_candidates(cam.H, cam.width, cam.height)
    windows = d["windows"]
    n_feat = sum(1 for w_ in windows if w_["ok"])
    n_bev = sum(1 for w_ in windows if not w_["ok"] and w_["fallback"] and w_["fallback"]["ok"])
    integ = d.get("integrate", {})
    ls_conf = ls["conf"] if ls else np.array([])
    seen = {f.i for f in dets.frames for o in f.objects if o.track == other}
    skipped: Counter = Counter()
    for f in dets.frames:
        for o in f.objects:
            if o.track != other:
                continue
            if f.i >= imp_frame:
                skipped["at or after impact (not measured by design)"] += 1
            elif z_b[f.i] is None:
                x1, y1, x2, y2 = o.bbox
                if y2 >= cam.height - 3 or x1 <= 2 or x2 >= cam.width - 3:
                    skipped["box cut off by the frame edge"] += 1
                else:
                    skipped["ground point invalid, behind the camera or beyond 120 m"] += 1
    area: Counter = Counter()
    for f in dets.frames[max(0, imp_frame - 15) : imp_frame + 1]:
        for o in f.objects:
            if o.track is not None and o.cls in VEHICLES:
                area[o.track] += (o.bbox[2] - o.bbox[0]) * (o.bbox[3] - o.bbox[1])
    cls_of = {tr.track: tr.cls for tr in dets.tracks}
    b_pre = [i for i in range(n) if z_b[i] is not None]
    b_dist = [float(np.hypot(*world_to_ego(poses[i], np.asarray(z_b[i]))[0])) for i in b_pre]
    fi = d["find_impact"]
    a_speed_pre = series["a_smooth"][max(0, imp_frame - 5) : imp_frame]
    tb = time_base_report(video_path, vinfo.fps, [f.src_t for f in manifest.frames])
    assumptions = [
        {
            "what": "optical centre at the centre of the whole frame",
            "value": [cam.width / 2, cam.height / 2],
            "used": True,
            "affects": "focal length, camera height, camera ground point (origin of every ego distance), signal "
            "geometry",
        },
        {
            "what": "lens angle",
            "value": f"{R.DEFAULT_HFOV_DEG:.0f}° across the full frame width",
            "used": cam.focal_source == "assumed",
            "affects": "focal length when it can't be measured from the rectangle",
        },
        {
            "what": "calibrated rectangle size",
            "value": {"width_m": calib.width_m, "length_m": calib.length_m, "mode": calib.mode},
            "used": True,
            "affects": "every distance and speed scales with these",
        },
        {"what": "flat road plane", "value": True, "used": True, "affects": "every projected position"},
        {
            "what": "camera ahead of A's centre (m)",
            "value": R.CAM_AHEAD_OF_CENTRE_M,
            "used": True,
            "affects": "A's footprint position",
        },
        {"what": "A's size (m)", "value": R.SIZES["car"], "used": True, "affects": "impact contact geometry"},
        {
            "what": "B's size from its class",
            "value": {"class": other_cls, "size_m": list(size_b)},
            "used": True,
            "affects": "B's depth push-back and footprint",
        },
        {
            "what": "box bottom edge wobble",
            "value": f"{R.PIXEL_ERR} px",
            "used": True,
            "affects": "B's measurement sigma",
        },
        {
            "what": "other vehicle = largest summed box area in the 1.5 s before impact (no tap)",
            "value": other,
            "used": calib.other is None,
            "affects": "which vehicle is B",
        },
        {
            "what": "mast-arm signal height (m)",
            "value": R.MAST_HEIGHT_M,
            "used": True,
            "affects": "which light governs A",
        },
        {
            "what": "camera height fallback when not recovered (m)",
            "value": 1.3,
            "used": cam.cam_height is None,
            "affects": "B sigma",
        },
    ]
    checks = [
        {
            "stage": "input",
            "check": "frame timestamps match index / fps",
            "ok": (not tb.get("checked"))
            or (
                tb["max_abs_err_index_vs_pts_s"] < 1e-3
                and not tb["variable_frame_rate"]
                and tb["max_abs_err_picked_frames_s"] <= 0.5 / vinfo.fps + 1e-3
            ),
            "detail": tb.get("max_abs_err_picked_frames_s"),
        },
        {
            "stage": "input",
            "check": "frame is a single camera view (optical centre on the road view)",
            "ok": None,
            "detail": "not checked automatically: look at the frame (Section 3 adds layout detection)",
        },
        {
            "stage": "calibration",
            "check": "all 4 corners snapped to paint",
            "ok": sum(c["moved"] for c in corners) == 4,
            "detail": f"{sum(c['moved'] for c in corners)}/4 snapped; not: "
            + (", ".join(c["corner"] for c in corners if not c["moved"]) or "none"),
        },
        {
            "stage": "camera",
            "check": "focal length measured from the rectangle",
            "ok": cam.focal_source == "homography",
            "detail": focal,
        },
        {
            "stage": "camera",
            "check": "camera height plausible (0.9-3.0 m)",
            "ok": cam.cam_height is not None and 0.9 < cam.cam_height < 3.0,
            "detail": cam.cam_height,
        },
        {
            "stage": "own-motion",
            "check": "A's speed: feature windows agree with the line-scan (within 25 %)",
            "ok": _agree(win_mph, ls_mph),
            "detail": {"feature_windows_median_mph": _med(win_mph), "line_scan_median_mph": _med(ls_mph)},
        },
        {
            "stage": "own-motion",
            "check": "own-motion measured on ≥ 80 % of the clip",
            "ok": report.ego_frames_ok >= 0.8 * report.ego_frames_total,
            "detail": f"{report.ego_frames_ok}/{report.ego_frames_total}",
        },
        {
            "stage": "other vehicle",
            "check": "B chosen by the user's tap",
            "ok": calib.other is not None,
            "detail": {
                "chosen": other,
                "class": cls_of.get(other),
                "box_area_last_1.5s": dict(area.most_common(5)),
                "classes": {k: cls_of.get(k) for k, _ in area.most_common(5)},
            },
        },
        {
            "stage": "other vehicle",
            "check": "B measured in ≥ 10 frames before impact",
            "ok": len(b_pre) >= 10,
            "detail": len(b_pre),
        },
        {
            "stage": "impact",
            "check": "footprints within 2 m at the confirmed impact",
            "ok": fi["gap_m"] <= 2.0,
            "detail": {"gap_m": round(fi["gap_m"], 2), "track_contact_t": round(fi["t"], 2), "confirmed_t": impact_t},
        },
        {
            "stage": "facts",
            "check": "more than the impact fact was extracted",
            "ok": len({f.type for f in facts} - {"impact"}) > 0,
            "detail": {"types": sorted({f.type for f in facts}), "posted_limit_mph": meta.posted_limit_mph},
        },
        {"stage": "verdict", "check": "a rule fired", "ok": bool(verdict.fired_rules), "detail": None},
    ]
    payload = {
        "case": meta.case_id,
        "description": meta.description,
        "location_type": meta.location_type,
        "checks": checks,
        "first_failing_check": next((c for c in checks if c["ok"] is False), None),
        "stages": {
            "input": {
                "file": video_path.name if video_path else None,
                "sha256": vinfo.evidence_sha256,
                "size_px": [vinfo.width, vinfo.height],
                "fps": vinfo.fps,
                "frames": vinfo.frame_count,
                "duration_s": vinfo.duration_s,
                "time_base": tb,
            },
            "impact": {
                "auto_t": impact.auto_t,
                "confirmed_t": impact.confirmed_t,
                "signals": impact.signals,
                "crop": impact.crop.model_dump() if impact.crop else None,
            },
            "frames": {
                "fps": fps,
                "count": n,
                "clip_start_s": manifest.clip_start_s,
                "impact_t_clip": impact_t,
                "mapping": "src_t = clip_start + k / 10, decoded at frame index round(src_t * fps)",
            },
            "detection": {
                "model": dets.model,
                "classes": dict(Counter(o.cls for f in dets.frames for o in f.objects)),
                "tracks": [tr.model_dump() for tr in dets.tracks][:12],
                "hood_row": dets.hood_row,
                "static_mask_fraction": None if static_mask is None else round(float((static_mask > 0).mean()), 3),
            },
            "calibration": {
                "clicked": clicked,
                "mode": calib.mode,
                "width_m": calib.width_m,
                "length_m": calib.length_m,
                "calib_frame": calib.frame,
                "corners": corners,
                "snapped_count": d["snap"]["result"][1],
            },
            "camera": {
                "focal_px": round(cam.f, 1),
                "focal_source": cam.focal_source,
                "focal_candidates": focal,
                "principal_point_assumed": [cam.width / 2, cam.height / 2],
                "camera_height_m": cam.cam_height,
                "camera_ground_point_rect_m": cam.foot.round(2).tolist(),
                "horizon": ctx["horizon"],
                "lane_vanishing_point": ctx["vp"],
                "warnings": cam.warnings,
            },
            "own_motion": {
                "source": "original video at source fps" if d.get("ego_from_video") else "analysis frames",
                "window_frames": K,
                "windows": len(windows),
                "windows_features_ok": n_feat,
                "windows_birdseye_fallback_ok": n_bev,
                "windows_failed": len(windows) - n_feat - n_bev,
                "feature_windows": [_window_summary(j, w_, K, src_fps, ego_px) for j, w_ in enumerate(windows)],
                "line_scan_conf_ge_0.5_fraction": round(float((ls_conf >= 0.5).mean()), 3) if len(ls_conf) else None,
                "steps_good_after_outlier_rejection": integ.get("good"),
                "steps_total": integ.get("n"),
                "line_scan_mph_conf_ge_0.5": _dist(ls["m_per_frame"][ls_conf >= 0.5] * src_fps * MPH)
                if len(ls_conf)
                else None,
                "line_scan_mph_conf_ge_0.5_pre_impact": _dist(
                    ls["m_per_frame"][(ls_conf >= 0.5) & (ls_t < impact_t - 0.2)] * src_fps * MPH
                )
                if len(ls_conf)
                else None,
                "timeline_0.2s": _timeline(ls, integ, windows, K, src_fps),
                "integrator_output_step_mph_pre_impact": _dist(
                    (np.linalg.norm(np.diff(integ["poses"][:, :2], axis=0), axis=1) * src_fps * MPH)[
                        : int((impact_t - 0.2) * src_fps)
                    ]
                )
                if integ
                else None,
                "integrator_input_step_mph": _dist(integ["input_fwd_m"] * src_fps * MPH) if integ else None,
                "integrator_output_step_mph": _dist(
                    np.linalg.norm(np.diff(integ["poses"][:, :2], axis=0), axis=1) * src_fps * MPH
                )
                if integ
                else None,
                "a_speed_mph_last_0.5s_before_impact": [round(float(v) * MPH, 1) for v in a_speed_pre],
                "a_speed_mph_median_pre_impact": round(float(np.median(series["a_smooth"][:imp_frame])) * MPH, 1),
            },
            "other_vehicle": {
                "track": other,
                "class": other_cls,
                "size_m": list(size_b),
                "frames_with_box": len(seen),
                "frames_measured": len(b_pre),
                "skipped": dict(skipped),
                "distance_m": {"min": round(min(b_dist), 1), "max": round(max(b_dist), 1)} if b_dist else None,
                "sigma_m": {
                    "min": round(min(sig_b[i] for i in b_pre), 2),
                    "max": round(max(sig_b[i] for i in b_pre), 2),
                }
                if b_pre
                else None,
                "b_speed_mph_median_pre_impact": round(float(np.median(series["b_smooth"][:imp_frame])) * MPH, 1),
            },
            "impact_reconstruction": {
                "track_contact_t": round(fi["t"], 3),
                "gap_m": round(fi["gap_m"], 3),
                "scene_impact": scene.impact.model_dump(),
            },
            "replay_labels": {
                "what_is_shown": "vehicle speed at the current replay time; after the impact frame the "
                "pipeline replaces motion with a shared slide to rest (speed decays to 0)",
                "a_mph_at_end": round(float(series["a_scene"][-1]) * MPH, 1),
                "b_mph_at_end": round(float(series["b_scene"][-1]) * MPH, 1),
            },
            "overlay": {k: ov.get(k) for k in ("available", "engine", "limit_mph", "limit_votes", "speed_readings")}
            | {"check": report.overlay_check, "speeds": ocr_pts},
            "facts": [f.model_dump() for f in facts],
            "verdict": {
                "status": verdict.status,
                "split": _dump(verdict.split),
                "split_range": _dump(verdict.split_range),
                "scores": _dump(verdict.scores),
                "fired_rules": [_dump(r) for r in verdict.fired_rules],
            },
            "report": report.model_dump(),
        },
        "assumptions": assumptions,
        "rerun_matches_stored": None
        if stored_recon is None
        else {
            k: {"stored": stored_recon.get(k), "rerun": report.model_dump().get(k)}
            for k in ("focal_px", "camera_height_m", "ego_frames_ok", "other_track", "confidence", "corners_snapped")
        },
        "outputs": {"video": "debug.mp4", "plots": "speeds.png"},
    }
    (out_dir / "debug.json").write_text(json.dumps(payload, indent=2, default=_json))
    return out_dir / "debug.json"


def _overlay(case_dir: Path, manifest, sha: str) -> dict:
    from crashlens.pipeline import overlay

    p = case_dir / "overlay.json"
    if p.is_file() and json.loads(p.read_text()).get("evidence_sha256") == sha:
        return json.loads(p.read_text())
    step = max(1, int(round(overlay.SAMPLE_EVERY_S * manifest.fps)))
    frames = [(f.t, cv2.imread(str(case_dir / manifest.dir / f.file))) for f in manifest.frames[::step]]
    return overlay.read_frames([(t, im) for t, im in frames if im is not None], sha)


def _window_summary(j: int, w: dict, K: int, src_fps: float, ego_px) -> dict:
    """One own-motion window: where its features were in the image, how far they moved, what the fit said."""
    out = {
        "t_start_s": round(j * K / src_fps, 3),
        "ok": w["ok"],
        "inliers": w["inliers"],
        "speed_mph": round(math.hypot(*w["d"]) / max(1, w["n_frames"] - 1) * src_fps * MPH, 1) if w["ok"] else None,
        "fallback": w["fallback"],
    }
    if w["pts"] is not None:
        e0, e1, inl = w["pts"]
        p0, p1 = ego_px(e0), ego_px(e1)
        mv = np.linalg.norm(p1 - p0, axis=1)
        out.update(
            {
                "features": len(e0),
                "inlier_mask_count": None if inl is None else int(inl.sum()),
                "image_x_range": [round(float(np.nanmin(p0[:, 0])), 0), round(float(np.nanmax(p0[:, 0])), 0)],
                "image_y_range": [round(float(np.nanmin(p0[:, 1])), 0), round(float(np.nanmax(p0[:, 1])), 0)],
                "image_motion_px_median": round(float(np.nanmedian(mv)), 1),
                "road_motion_m_median": round(float(np.median(np.linalg.norm(e1 - e0, axis=1))), 3),
            }
        )
    return out


def _timeline(ls, integ, windows, K: int, src_fps: float) -> list[dict]:
    """Per 0.2 s: what each own-speed cue read and what the integrator made of it (mph)."""
    if not integ:
        return []
    inp = integ["input_fwd_m"] * src_fps * MPH
    out = np.linalg.norm(np.diff(integ["poses"][:, :2], axis=0), axis=1) * src_fps * MPH
    lsm = ls["m_per_frame"] * src_fps * MPH if ls else None
    rows = []
    for j in range(0, len(inp), K):
        sl = slice(j, j + K)
        w = windows[j // K] if j // K < len(windows) else None
        lsv = lsm[sl][ls["conf"][sl] >= 0.5] if ls is not None else np.array([])
        rows.append(
            {
                "t": round(j / src_fps, 2),
                "line_scan_conf_ge_0.5": [round(float(x), 0) for x in lsv],
                "feature_window": None
                if not w or not w["ok"]
                else round(math.hypot(*w["d"]) / max(1, w["n_frames"] - 1) * src_fps * MPH, 1),
                "fallback": None
                if not w or not w.get("fallback")
                else (
                    round(math.hypot(*w["fallback"]["d"]) / max(1, w["n_frames"] - 1) * src_fps * MPH, 1)
                    if w["fallback"]["ok"]
                    else "failed"
                ),
                "integrator_input_median": _med(inp[sl]),
                "integrator_output": _med(out[sl]),
            }
        )
    return rows


def _med(x) -> float | None:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return round(float(np.median(x)), 1) if len(x) else None


def _agree(a, b) -> bool | None:
    ma, mb = _med(a), _med(b)
    if ma is None or mb is None or max(ma, mb) == 0:
        return None
    return abs(ma - mb) <= 0.25 * max(ma, mb)


def _dist(x) -> dict:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if not len(x):
        return {"n": 0}
    return {
        "n": int(len(x)),
        "p10": round(float(np.percentile(x, 10)), 1),
        "median": round(float(np.median(x)), 1),
        "p90": round(float(np.percentile(x, 90)), 1),
        "share_below_2mph": round(float((x < 2).mean()), 2),
    }


def _dump(o):
    return o.model_dump() if hasattr(o, "model_dump") else o


def _json(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    return str(o)


def dash_check(case_dir: Path) -> Path:
    """Calibration frame with the paint runs along both calibrated lane lines marked (start / end of each bright
    run) and labelled with the distance the homography gives them, plus where 12.19 m and 24.38 m fall: is the far
    pair of corners one dash cycle from the near pair, or more? Writes debug/calibration_dashes.png (zoomed)."""
    from crashlens.schemas import Calibration, FramesManifest

    calib = Calibration.model_validate_json((case_dir / "calibration.json").read_text())
    man = FramesManifest.model_validate_json((case_dir / "frames.json").read_text())
    img = cv2.imread(str(case_dir / man.dir / man.frames[calib.frame].file))
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    H = np.array(calib.homography)
    out = img.copy()
    ys = np.arange(0.0, 2.6 * calib.length_m, 0.05)
    for x_line, col in ((0.0, (0, 200, 255)), (calib.width_m, (0, 255, 0))):
        px = rect_to_px(H, np.c_[np.full_like(ys, x_line), ys])
        ok = (px[:, 0] > 3) & (px[:, 0] < g.shape[1] - 4) & (px[:, 1] > 3) & (px[:, 1] < g.shape[0] - 4)
        prof = np.array(
            [g[int(v) - 1 : int(v) + 2, int(u) - 2 : int(u) + 3].max() if k else np.nan for (u, v), k in zip(px, ok)]
        )
        base = np.nanmedian(prof)
        bright = prof > base + 0.5 * (np.nanpercentile(prof, 98) - base)
        edges = np.nonzero(np.diff(bright.astype(int)) != 0)[0]
        cv2.polylines(out, [px[ok].astype(np.int32)], False, col, 1, cv2.LINE_AA)
        for i in edges:
            u, v = px[i]
            if not ok[i]:
                continue
            start = bright[i + 1]
            cv2.circle(out, (int(u), int(v)), 3, (255, 255, 255) if start else (0, 0, 255), -1)
            cv2.putText(out, f"{ys[i]:.1f}", (int(u) + 6, int(v) + 3), cv2.FONT_HERSHEY_SIMPLEX, 0.32, col, 1)
    for dist, lab in ((calib.length_m, "12.19 m (your far corners)"), (2 * calib.length_m, "24.38 m")):
        a_, b_ = rect_to_px(H, np.array([[-0.5, dist], [calib.width_m + 0.5, dist]]))
        cv2.line(out, tuple(a_.astype(int)), tuple(b_.astype(int)), (255, 0, 255), 1, cv2.LINE_AA)
        cv2.putText(out, lab, (int(b_[0]) + 6, int(b_[1])), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 0, 255), 1)
    for u, v in calib.points:
        cv2.drawMarker(out, (int(u), int(v)), (255, 0, 255), cv2.MARKER_CROSS, 10, 1)
    q = np.array(calib.points)
    x0, x1 = int(max(0, q[:, 0].min() - 120)), int(min(img.shape[1], q[:, 0].max() + 160))
    y0, y1 = (
        int(max(0, rect_to_px(H, np.array([[0, 2.6 * calib.length_m]]))[0, 1] - 20)),
        int(min(img.shape[0], q[:, 1].max() + 30)),
    )
    crop = cv2.resize(out[y0:y1, x0:x1], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    cv2.putText(
        crop,
        "white dot = paint run starts, red dot = ends; numbers = distance (m) from the near corners "
        "per your calibration",
        (8, 18),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (255, 255, 255),
        1,
    )
    path = case_dir / "debug" / "calibration_dashes.png"
    path.parent.mkdir(exist_ok=True)
    cv2.imwrite(str(path), crop)
    return path


def make_sample_case(name: str) -> str:
    """Run a rendered sample through the real pipeline (noise 1.5 px, seed 1, like make eval) and keep the case."""
    import eval_samples

    return eval_samples.evaluate(name, 1.5, 1)["case_id"]


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--case", help="case id under the data directory")
    g.add_argument(
        "--sample", help="rendered sample name: create a case from samples/<name>, then debug it with its truth"
    )
    ap.add_argument("--data-dir", type=Path, help="data directory holding cases/ (default: the app's)")
    ap.add_argument(
        "--dashes", action="store_true", help="only write debug/calibration_dashes.png (dash spacing check)"
    )
    a = ap.parse_args()
    from crashlens import store

    if a.data_dir:
        store.DATA_DIR = a.data_dir

    truth = None
    case = a.case
    if a.sample:
        case = make_sample_case(a.sample)
        truth = ROOT / "samples" / a.sample / "truth.json"
        print(f"sample {a.sample} -> case {case}")
    if a.dashes:
        print(f"wrote {dash_check(store.DATA_DIR / 'cases' / case)}")
        return
    path = debug_case(store.DATA_DIR / "cases" / case, truth)
    p = json.loads(path.read_text())
    print(f"wrote {path.parent}/debug.mp4, speeds.png, debug.json")
    for c in p.get("checks", []):
        mark = {True: "ok  ", False: "FAIL", None: "look"}[c["ok"]]
        print(f"  [{mark}] {c['stage']}: {c['check']}")


if __name__ == "__main__":
    main()
