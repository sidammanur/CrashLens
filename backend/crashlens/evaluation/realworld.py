"""Real-world measurement accuracy: run the CrashLens pipeline on a dataset sequence and score it against labels.

The camera car is vehicle A; every vehicle the pipeline detects and tracks is scored as a candidate B. The same
functions the app uses are called (frame extraction at 10 fps, YOLO + ByteTrack detection with the app's cleaning,
camera recovery, ego-motion, box projection, Kalman/RTS smoothing). Nothing is tuned to a dataset.

Two calibrations:
  ORACLE     the dataset's true intrinsics and camera height: a level-camera road rectangle projected with the true
             projection matrix, and the camera's focal length, height and ground point set to their true values.
             An upper bound on what the geometry can do.
  REALISTIC  what a user gets: four points on the lane lines (found by evaluation.lanefind, standing in for clicks),
             snapped to the paint by the app, the app's default lane width and lens angle ("width only" mode),
             and the focal length and height the app recovers from them.
"""

from __future__ import annotations

import dataclasses
import json
import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .. import vehicles
from ..pipeline import perception, video
from ..pipeline import reconstruct as rc
from ..schemas import Detections, FrameEntry, FramesManifest, VideoInfo
from . import degrade

APP_LANE_WIDTH_M = 3.66  # the calibration screen's default lane width
APP_HFOV_DEG = 110.0  # the calibration screen's default lens angle ("width only" mode)
ORACLE_RECT = (3.5, 8.0, 20.0)  # width, near, far (m) of the oracle's road rectangle
BUCKETS = ((0, 10, "0-10 m"), (10, 20, "10-20 m"), (20, 40, "20-40 m"), (40, math.inf, "40+ m"))
LANE_W_TRUTH = 3.5  # lane width used to turn labelled lateral offsets into lanes (both sides use the same)
SPEED_WARMUP = 10  # analysis frames (1 s) at the start of each track before its speed is scored


@dataclass
class Calibration:
    mode: str  # "oracle" | "realistic"
    points: list
    width_m: float
    length_m: float
    hfov_deg: float | None = None
    oracle: dict | None = None  # {"f", "cam_height", "foot"} for the oracle


def oracle_calibration(P: np.ndarray, size: tuple[int, int], cam_height: float) -> Calibration:
    width, near, far = ORACLE_RECT
    pts = []
    for x, z in ((-width / 2, near), (width / 2, near), (width / 2, far), (-width / 2, far)):
        u, v, w = P @ np.array([x, cam_height, z, 1.0])
        pts.append([float(u / w), float(v / w)])
    off = float(P[0, 3] / P[0, 0])  # this camera sits `off` metres right of the projection's origin
    return Calibration(
        "oracle",
        pts,
        width,
        far - near,
        oracle={"f": float(P[0, 0]), "cam_height": cam_height, "foot": [width / 2 - off, -near]},
    )


def realistic_calibration(
    points, size: tuple[int, int], hfov_deg: float = APP_HFOV_DEG, width_m: float = APP_LANE_WIDTH_M
) -> Calibration:
    """The app's "width only" calibration: corners on the lane lines, a lane width and a lens angle."""
    w, h = size
    length = rc.length_from_lens(points, width_m, w, h, hfov_deg)
    return Calibration("realistic", [list(map(float, p)) for p in points], width_m, length, hfov_deg)


def camera_for(cal: Calibration, width: int, height: int, gray: np.ndarray | None = None) -> rc.Camera:
    # gray: the frame the corners are snapped on (colour preferred: first_frame)
    """The app's camera from the calibration (realistic: corners snapped to the paint first, as reconstruct does)."""
    pts = cal.points
    snapped = 0
    if cal.oracle is None and gray is not None:
        pts, snapped = rc.snap_corners(gray, cal.points)
    try:
        H = rc.homography(pts, cal.width_m, cal.length_m)
    except rc.ReconstructionError:  # snapping broke the shape: use the corners as placed (as reconstruct() does)
        pts, snapped = cal.points, 0
        H = rc.homography(pts, cal.width_m, cal.length_m)
    cam = rc.solve_camera(
        H,
        width,
        height,
        height_range=vehicles.camera_height_range("car"),
        vehicle="car",
        fallback_hfov_deg=cal.hfov_deg,
    )
    if cal.oracle is not None:
        cam = dataclasses.replace(
            cam,
            f=cal.oracle["f"],
            focal_source="oracle",
            cam_height=cal.oracle["cam_height"],
            foot=np.array(cal.oracle["foot"], float),
            fwd=np.array([0.0, 1.0]),
        )
    cam.warnings = list(cam.warnings) + ([f"{snapped} of 4 corners snapped"] if cal.oracle is None else [])
    return cam


# ------------------------------------------------------------------ running the pipeline
def prepare_case(frames, fps: float, kind: str, case_dir: Path) -> dict:
    """Degrade, encode as H.264, and extract 10-fps analysis frames with the app's own extractor. `frames` may be any
    iterable for the clean variant (streamed); degradations need a list."""
    case_dir.mkdir(parents=True, exist_ok=True)
    out, out_fps = (frames, fps) if kind == "clean" else degrade.apply(list(frames), fps, kind)
    src = case_dir / "original.mp4"
    enc = degrade.write_video(out, out_fps, src, crf=degrade.CRF_HEAVY if kind == "h264_heavy" else degrade.CRF_CLEAN)
    pr = video.probe(src)
    duration = enc["frames"] / out_fps
    n = max(1, int(math.floor(round(duration * video.OUT_FPS, 6))))
    times = [round(k / video.OUT_FPS, 4) for k in range(n)]
    video.extract(src, pr.fps, pr.frame_count, times, case_dir / "frames")
    (case_dir / "video.json").write_text(
        VideoInfo(
            evidence_sha256=kind,
            fps=pr.fps,
            frame_count=pr.frame_count,
            duration_s=duration,
            width=pr.width,
            height=pr.height,
            thumb_fps=1.0,
            thumbs=[],
        ).model_dump_json()
    )
    (case_dir / "frames.json").write_text(
        FramesManifest(
            evidence_sha256=kind,
            fps=video.OUT_FPS,
            clip_start_s=0.0,
            impact_t_clip=duration + 60.0,  # no crash: nothing is treated as post-impact
            source_fps=pr.fps,
            dir="frames",
            frames=[FrameEntry(i=k, t=t, src_t=t, file=f"{k:03d}.jpg") for k, t in enumerate(times)],
        ).model_dump_json()
    )
    return {"video": src, "src_fps": pr.fps, "n": n, "size": (pr.width, pr.height), **enc}


def detect(case_dir: Path) -> Detections:
    return perception.detect(case_dir)


def first_gray(case_dir: Path, k: int = 0) -> np.ndarray:
    return cv2.imread(str(case_dir / "frames" / f"{k:03d}.jpg"), cv2.IMREAD_GRAYSCALE)


def first_frame(case_dir: Path, k: int = 0) -> np.ndarray:
    """The frame in colour, as the app snaps corners on it (yellow paint)."""
    return cv2.imread(str(case_dir / "frames" / f"{k:03d}.jpg"), cv2.IMREAD_COLOR)


def measure(case_dir: Path, info: dict, dets: Detections, cam: rc.Camera, cal: Calibration) -> dict:
    """Camera-car speed per analysis frame, and each detected vehicle's smoothed position (camera car's frame:
    x right, y forward, m) and ground speed per frame where it was measured."""
    n = info["n"]
    t = np.arange(n) / video.OUT_FPS
    mask_p = case_dir / "static_mask.png"
    static_mask = cv2.imread(str(mask_p), cv2.IMREAD_GRAYSCALE) if mask_p.is_file() else None
    bev = rc.make_bev(cam, rc.lane_lateral_range(cam, cal.width_m, cal.length_m))
    res = rc.ego_from_video(
        info["video"],
        info["src_fps"],
        0.0,
        n,
        video.OUT_FPS,
        cam,
        bev,
        static_mask,
        dets,
        impact_t_clip=n / video.OUT_FPS + 60.0,
        line_width_m=cal.width_m,
        hood_row=dets.hood_row,
    )
    if res is None:
        raise ValueError("ego-motion could not be measured")
    poses, good, total = res
    a_meas = [
        poses[i, :2] - rc.CAM_AHEAD_OF_CENTRE_M * np.array([math.cos(poses[i, 2]), math.sin(poses[i, 2])])
        for i in range(n)
    ]
    a_states, _ = rc.kalman_smooth(t, a_meas, [0.12] * n, accel_std=2.5)
    merged = rc.merge_fragments(dets)
    tracks = {}
    for tr in merged.tracks:
        if tr.cls not in rc.VEHICLE_CLS:
            continue
        boxes = rc.other_boxes(merged, tr.track)
        size = vehicles.size(vehicles.suggest(tr.cls)[0])
        z, sig = rc.measure_other(boxes, cam, poses, n, size, None, n)
        if sum(v is not None for v in z) < 3:
            continue
        st, _ = rc.kalman_smooth(t, z, sig, accel_std=6.0)
        z, sig = rc.measure_other(boxes, cam, poses, n, size, rc.headings(st), n)
        if sum(v is not None for v in z) < 3:
            continue
        st, _ = rc.kalman_smooth(t, z, sig, accel_std=6.0)
        ks = [k for k in range(n) if z[k] is not None]
        tracks[tr.track] = {
            "cls": tr.cls,
            "first": ks[0],
            "frames": {
                k: {
                    "bbox": list(boxes[k].bbox),
                    "est": rc.world_to_ego_xy(poses[k], st[k, :2]).tolist(),
                    "raw": rc.world_to_ego_xy(poses[k], z[k]).tolist(),
                    "speed": float(math.hypot(st[k, 2], st[k, 3])),
                }
                for k in ks
            },
        }
    return {
        "ego_speed": np.hypot(a_states[:, 2], a_states[:, 3]),
        "ego_tracked_fraction": good / max(1, total),
        "tracks": tracks,
        "camera": {
            "f": round(float(cam.f), 1),
            "focal_source": cam.focal_source,
            "cam_height_m": None if cam.cam_height is None else round(float(cam.cam_height), 3),
            "warnings": cam.warnings,
        },
    }


# ------------------------------------------------------------------ scoring
def iou(a, b) -> float:
    return perception.iou(a, b)


def match(est: list[tuple[int, tuple]], gt: list[tuple[int, tuple]], thr: float = 0.5) -> list[tuple[int, int]]:
    """Greedy one-to-one matching of boxes by overlap (IoU >= thr). Returns (est id, gt id) pairs."""
    cand = sorted(((iou(eb, gb), ei, gi) for ei, eb in est for gi, gb in gt), reverse=True)
    used_e, used_g, out = set(), set(), []
    for v, ei, gi in cand:
        if v < thr:
            break
        if ei in used_e or gi in used_g:
            continue
        used_e.add(ei)
        used_g.add(gi)
        out.append((ei, gi))
    return out


def _stats(err: np.ndarray) -> dict:
    a = np.abs(err)
    return {
        "mae_m": round(float(a.mean()), 3),
        "median_m": round(float(np.median(a)), 3),
        "p90_m": round(float(np.percentile(a, 90)), 3),
        "bias_m": round(float(err.mean()), 3),
    }


def position_buckets(pairs: list[dict], key: str = "est") -> list[dict]:
    out = []
    for lo, hi, name in BUCKETS:
        sel = [p for p in pairs if lo <= math.hypot(*p["gt"]) < hi]
        row: dict = {"range": name, "n": len(sel)}
        if sel:
            gt = np.array([p["gt"] for p in sel])
            est = np.array([p[key] for p in sel])
            dlong, dlat = est[:, 1] - gt[:, 1], est[:, 0] - gt[:, 0]
            rng = np.hypot(gt[:, 0], gt[:, 1])
            ls, ts = _stats(dlong), _stats(dlat)
            row |= {f"long_{k}": v for k, v in ls.items()} | {f"lat_{k}": v for k, v in ts.items()}
            row["long_median_pct"] = round(float(np.median(100 * np.abs(dlong) / rng)), 2)
        out.append(row)
    return out


def lane_of(x: float, lane_w: float) -> int:
    return int(round(x / lane_w))


def speed_summary(est: np.ndarray, truth: np.ndarray, min_pct_speed: float = 2.0) -> dict:
    est, truth = np.asarray(est, float), np.asarray(truth, float)
    if len(est) == 0:
        return {"n": 0}
    err = est - truth
    moving = truth >= min_pct_speed
    return {
        "n": int(len(err)),
        "mae_ms": round(float(np.abs(err).mean()), 3),
        "median_abs_ms": round(float(np.median(np.abs(err))), 3),
        "p90_abs_ms": round(float(np.percentile(np.abs(err), 90)), 3),
        "bias_ms": round(float(err.mean()), 3),
        "median_pct": round(float(np.median(100 * np.abs(err[moving]) / truth[moving])), 2) if moving.any() else None,
        "n_pct": int(moving.sum()),
    }


def to_json(obj) -> str:
    return json.dumps(obj, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))


def merge_lateral(along: dict, lat: dict) -> tuple[dict, int]:
    """A hybrid measurement: every track position's along-road coordinate (and speeds, ego speed) from `along`, its
    across-road coordinate from `lat` (the same detections measured with another calibration; track ids match).
    Frames `lat` has no position for are dropped. Returns (measurement, frames dropped); inputs are not modified."""
    import copy

    out = copy.deepcopy(along)
    dropped = 0
    for tid, tr in out["tracks"].items():
        lf = lat["tracks"].get(tid, {}).get("frames", {})
        keep = {}
        for k, fr in tr["frames"].items():
            if k not in lf:
                dropped += 1
                continue
            fr["est"] = [lf[k]["est"][0], fr["est"][1]]
            fr["raw"] = [lf[k]["raw"][0], fr["raw"][1]]
            keep[k] = fr
        tr["frames"] = keep
    return out, dropped
