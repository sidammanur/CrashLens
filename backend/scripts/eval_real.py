"""Real-world measurement accuracy of the CrashLens pipeline on labelled driving data (KITTI tracking, Argoverse 2).

  python scripts/eval_real.py --dataset kitti --split test            # KITTI-TEST (validation/kitti_split.json)
  python scripts/eval_real.py --dataset kitti --split tune --variants clean
  python scripts/eval_real.py --dataset av2                           # the 25 downloaded Argoverse 2 logs (clean)
  python scripts/eval_real.py --dataset kitti --split all --resummarize data/eval_real/kitti_<sha>/pairs.json

For every sequence and video variant (clean, then the dashcam degradations): encode the frames as H.264, extract
10-fps analysis frames with the app's extractor, detect and track with the app's detector, then measure with
  ORACLE     the dataset's true intrinsics and camera height (clean video; Argoverse 2 frames are undistorted first)
  REALISTIC  what a user gets: lane corners found in the picture (or hand-placed: MANUAL) and the app's calibration
Scores: camera-car speed vs GPS/IMU or poses (first second skipped), each matched vehicle's position along and
across the road vs its 3D label by range, its speed vs consecutive labels, and its lane on straight stretches.

Rules (the owner's): tuning uses KITTI-TUNE only; numbers for the README or resume come from KITTI-TEST or Argoverse 2.
Detections are cached in backend/data/eval_cache/ (gitignored; calibration never changes them). Summaries go to
results/real_<dataset>[_<split>][_<calibration>]_<sha>.{json,md}; every scored pair to backend/data/eval_real/.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import cv2  # noqa: E402
import numpy as np  # noqa: E402

from crashlens import lens  # noqa: E402
from crashlens.evaluation import av2, degrade, lanefind, lanefind_v1, provenance, realworld  # noqa: E402
from crashlens.evaluation import kitti_tracking as kt  # noqa: E402
from crashlens.schemas import Detections  # noqa: E402

CLICKS = BACKEND.parent / "validation" / "kitti_clicks.json"  # hand-placed corners (MANUAL calibration)
SPLIT = BACKEND.parent / "validation" / "kitti_split.json"
CACHE = BACKEND / "data" / "eval_cache"
VARIANTS = ("clean", "h264_heavy", "scale_0.67", "scale_0.44", "barrel", "fps_half", "motion_blur")
LANE_RANGE_M = 40.0
STRAIGHT_DEG = 3.0  # camera-car heading change over +-1 s below which a stretch counts as straight
FINDER = {"mode": "new"}  # --finder: new, old (v1, 0d32a01), hybrid (old across the road, new along it)
LENS = {"mode": "camera_type", "camera_type": "other"}  # set from --lens: "camera_type" (the app now) or "app110"


JITTER = {"px": 0.0}  # --click-jitter: user-like pixel noise on ideal clicks (clicked-calibration error model)


def jitter_clicks(pts, px: float, key: str) -> list:
    """Ideal clicks plus Gaussian pixel noise of SD `px`, seeded by the log/sequence name (reproducible)."""
    if not px:
        return list(pts)
    import zlib

    rng = np.random.default_rng(zlib.crc32(key.encode()))
    return [(float(u + rng.normal(0, px)), float(v + rng.normal(0, px))) for u, v in pts]


def lens_hfov(size) -> float:
    """The lens angle the realistic calibration assumes: the camera type's prior (KITTI's and Argoverse 2's cameras
    are "other"), or the app's old fixed 110 degrees for the before/after comparison."""
    return realworld.APP_HFOV_DEG if LENS["mode"] == "app110" else lens.hfov_for(LENS["camera_type"], *size)


# ------------------------------------------------------------------ datasets
@dataclass
class Item:
    """One sequence of a dataset, in the form the evaluation needs."""

    dataset: str
    name: str
    src_fps: float
    size: tuple[int, int]
    yaw: np.ndarray  # per analysis frame
    ego_speed: np.ndarray  # per analysis frame
    true_height: float
    true_f: float
    frames: Callable  # frames(undistort: bool) -> iterable of BGR images
    truth: Callable  # truth(distorted: bool) -> ground-truth tracks
    oracle: Callable  # oracle() -> realworld.Calibration (for undistorted frames)
    distorted: bool = False  # the raw frames carry lens distortion (the oracle undistorts them)
    ideal: Callable | None = None  # ideal(hood_row) -> (points, info): corners from an HD map (Argoverse 2)
    variants: tuple[str, ...] = ("clean",)
    extra: dict = field(default_factory=dict)


def kitti_items(root: Path, seqs: list[str]) -> list[Item]:
    out = []
    for s in seqs:
        seq = kt.load_sequence(root, s)
        yw = np.unwrap(np.arctan2(seq.poses[:, 1, 2], seq.poses[:, 0, 2]))  # camera z axis (forward) in the world
        out.append(
            Item(
                "kitti", s, kt.FPS, seq.size, yw, seq.ego_speed, kt.CAMERA_HEIGHT_M, float(seq.P2[0, 0]),
                frames=lambda undistort, seq=seq: [cv2.imread(str(p)) for p in seq.frames],
                truth=lambda distorted, seq=seq: kt.ground_truth_tracks(seq),
                oracle=lambda seq=seq: realworld.oracle_calibration(seq.P2, seq.size, kt.CAMERA_HEIGHT_M),
                variants=VARIANTS,
            )
        )  # fmt: skip
    return out


def _first_ideal(log, hood_row) -> tuple[list | None, dict]:
    """Ideal clicks on the first frame (every 1 s) where the car is in a mapped lane with both lines in view."""
    reasons = []
    for k in range(0, len(log.t), 10):
        pts, info = av2.ideal_clicks(log, k, hood_row)
        if pts is not None:
            return pts, {"source": "HD map (ideal clicks)", "frame": k} | info
        reasons.append(info["reason"])
    return None, {
        "failed": True,
        "most_common_reason": max(set(reasons), key=reasons.count) if reasons else "no frames",
    }


def av2_items(root: Path) -> list[Item]:
    out = []
    for name in (root / "logs.txt").read_text().split():
        log = av2.load_log(root / name)
        out.append(
            Item(
                "av2", name, log.src_fps, log.size, log.yaw, log.ego_speed, log.cam_height, log.fx,
                frames=lambda undistort, log=log: av2.frames(log, undistort),
                truth=lambda distorted, log=log: av2.ground_truth(log, distorted),
                oracle=lambda log=log: av2.oracle_calibration(log),
                distorted=True,
                ideal=lambda hood_row, log=log: _first_ideal(log, hood_row),
            )
        )  # fmt: skip
    return out


# ---------------------------------------------- cases (cached: detections never depend on calibration)
def case_for(item: Item, kind: str, undistort: bool) -> tuple[Path, dict, Detections]:
    d = CACHE / item.dataset / item.name / (kind + ("-undistorted" if undistort else ""))
    info_p, det_p = d / "info.json", d / "detections.json"
    if info_p.is_file() and det_p.is_file():
        info = json.loads(info_p.read_text())
        info["video"] = d / "original.mp4"
        return d, info, Detections.model_validate_json(det_p.read_text())
    info = realworld.prepare_case(item.frames(undistort), item.src_fps, kind, d)
    dets = realworld.detect(d)
    det_p.write_text(dets.model_dump_json())
    info_p.write_text(json.dumps({k: (str(v) if isinstance(v, Path) else v) for k, v in info.items()}))
    return d, info, dets


# ------------------------------------------------------------------ calibration helpers
def transform_box(b, kind: str, size: tuple[int, int], orig: tuple[int, int]):
    x1, y1, x2, y2 = b
    if kind.startswith("scale_"):
        s = size[0] / orig[0]
        return (x1 * s, y1 * s, x2 * s, y2 * s)
    if kind == "barrel":
        xs, ys = np.linspace(x1, x2, 5), np.linspace(y1, y2, 5)
        edge = np.array([[x, y] for x in xs for y in (y1, y2)] + [[x, y] for y in ys for x in (x1, x2)])
        d = degrade.distort_points(edge, *orig)
        return (d[:, 0].min(), d[:, 1].min(), d[:, 0].max(), d[:, 1].max())
    return b


def transform_points(pts, kind: str, size: tuple[int, int], orig: tuple[int, int]) -> list:
    if kind.startswith("scale_"):
        s = size[0] / orig[0]
        return [[u * s, v * s] for u, v in pts]
    if kind == "barrel":
        return degrade.distort_points(np.array(pts, float), *orig).tolist()
    return [list(p) for p in pts]


def app_rejects(cal: realworld.Calibration, case_dir: Path, k: int, size) -> str | None:
    """What the app's calibration screen would tell the user to fix: an implausible camera height, or one near the
    edge of the plausible range for a car (reconstruct.solve_camera's warnings). None if it accepts the corners."""
    cam = realworld.camera_for(cal, *size, realworld.first_frame(case_dir, k))
    bad = [w for w in cam.warnings if "camera height" in w.lower() or "could not be recovered" in w.lower()]
    return bad[0] if bad else None


def realistic_points(case_dir: Path, n: int, hood_row, size, finder=lanefind) -> tuple[list | None, dict]:
    """Corners a user would place: a painted pair if any frame has one (most corners on paint, then dashes, then the
    most visible line); else the low-confidence path (a curb or road edge on one side), labelled as such."""
    reasons, found, low = [], [], []
    for k in range(0, n, 20):  # one try every 2 s
        g = realworld.first_gray(case_dir, k)
        if g is None:
            break
        f = finder.propose(g, hood_row)
        if f.ok:
            found.append((f, k))
        elif getattr(f, "low_confidence", False):
            low.append((f, k))
        else:
            reasons.append(f.reason)
    ranked = sorted(
        found,
        key=lambda fk: (
            -getattr(fk[0], "straddles", 0),
            -fk[0].snapped,
            -sum(getattr(fk[0], "dashed", (0,))),
            -min(fk[0].support_px),
            fk[1],
        ),
    )
    ranked += sorted(low, key=lambda fk: (-fk[0].straddles, -fk[0].snapped, -min(fk[0].support_px), fk[1]))
    for f, k in ranked:  # the first the app accepts without a camera-height warning
        try:
            cal = realworld.realistic_calibration(f.points, size, lens_hfov(size))
        except Exception as e:  # noqa: BLE001 - the app refuses these corners
            reasons.append(f"calibration refused: {e}")
            continue
        why = app_rejects(cal, case_dir, k, size)
        if why is None:
            how = {"source": "automatic", "frame": k, "snapped": f.snapped,
                   "dashed": list(getattr(f, "dashed", ())), "straddles": getattr(f, "straddles", None)}  # fmt: skip
            if getattr(f, "low_confidence", False):
                how |= {"low_confidence": True, "why": f.reason}
            return f.points, how
        reasons.append(f"the app would warn: {why}")
    common = max(set(reasons), key=reasons.count) if reasons else "no frames"
    return None, {"source": "automatic", "failed": True, "tries": len(reasons), "most_common_reason": common}


# ------------------------------------------------------------------ scoring
def score(item: Item, gt: dict, m: dict, kind: str, size, n: int) -> dict:
    yw = item.yaw
    pairs, recall_hits, recall_all = [], 0, 0
    gt_by_frame: dict[int, list] = {}
    for tid, g in gt.items():
        for j, k in enumerate(g["frames"]):
            gt_by_frame.setdefault(int(k), []).append((tid, j))
    for k in range(min(n, len(yw))):
        est = [(tid, tuple(tr["frames"][k]["bbox"])) for tid, tr in m["tracks"].items() if k in tr["frames"]]
        gl = gt_by_frame.get(k, [])
        gboxes = [((tid, j), transform_box(gt[tid]["bbox"][j], kind, size, item.size)) for tid, j in gl]
        matched = realworld.match(est, gboxes)
        hit = {g for _, g in matched}
        for tid, j in gl:
            g = gt[tid]
            if math.hypot(*g["ego"][j]) <= LANE_RANGE_M and g["truncated"][j] < 0.3 and g["occluded"][j] <= 1:
                recall_all += 1
                recall_hits += (tid, j) in hit
        for e_id, (tid, j) in matched:
            g, tr = gt[tid], m["tracks"][e_id]
            fr = tr["frames"][k]
            straight = 10 <= k < len(yw) - 10 and abs(math.degrees(yw[k + 10] - yw[k - 10])) < STRAIGHT_DEG
            pairs.append(
                {
                    "seq": item.name,
                    "k": k,
                    "gt_track": str(tid),
                    "kind": g["kind"],
                    "cls": tr["cls"],
                    "occluded": int(g["occluded"][j]),
                    "gt": [float(g["ego"][j][0]), float(g["ego"][j][1])],
                    "est": fr["est"],
                    "raw": fr["raw"],
                    "gt_speed": g["speed"][j],
                    "est_speed": fr["speed"],
                    "age": k - tr["first"],
                    "straight": bool(straight),
                }
            )
    ks = np.arange(10, min(n, len(item.ego_speed)))
    ego = {"est": m["ego_speed"][ks].tolist(), "truth": item.ego_speed[ks].tolist()}
    return {"pairs": pairs, "recall": [recall_hits, recall_all], "ego": ego}


def summarize(pairs: list[dict], ego_est, ego_truth, recall) -> dict:
    sp = [p for p in pairs if p["gt_speed"] is not None and p["age"] >= realworld.SPEED_WARMUP]
    lane = [p for p in pairs if p["straight"] and math.hypot(*p["gt"]) <= LANE_RANGE_M]
    lw = realworld.LANE_W_TRUTH
    lane_ok = [realworld.lane_of(p["est"][0], lw) == realworld.lane_of(p["gt"][0], lw) for p in lane]
    return {
        "sequences": len({p["seq"] for p in pairs}),
        "ego_speed": realworld.speed_summary(np.array(ego_est), np.array(ego_truth)),
        "position": realworld.position_buckets(pairs),
        "position_unsmoothed": realworld.position_buckets(pairs, key="raw"),
        "other_speed": realworld.speed_summary(
            np.array([p["est_speed"] for p in sp]), np.array([p["gt_speed"] for p in sp])
        ),
        "other_speed_by_range": [
            {"range": name}
            | realworld.speed_summary(
                np.array([p["est_speed"] for p in sp if lo <= math.hypot(*p["gt"]) < hi]),
                np.array([p["gt_speed"] for p in sp if lo <= math.hypot(*p["gt"]) < hi]),
            )
            for lo, hi, name in realworld.BUCKETS
        ],
        "lane": {"n": len(lane), "accuracy": round(float(np.mean(lane_ok)), 4) if lane else None},
        "detection_recall_40m": {
            "matched": recall[0],
            "labelled": recall[1],
            "rate": round(recall[0] / recall[1], 4) if recall[1] else None,
        },
    }


def summarize_per(per: dict, keep: set[str] | None = None) -> dict:
    out = {}
    for key, v in per.items():
        pairs = [p for p in v["pairs"] if keep is None or p["seq"] in keep]
        seqs = [s for s in v["ego_by_seq"] if keep is None or s in keep]
        est = [x for s in seqs for x in v["ego_by_seq"][s][0]]
        truth = [x for s in seqs for x in v["ego_by_seq"][s][1]]
        rec = v.get("recall_by_seq", {})
        recall = [sum(rec[s][0] for s in seqs if s in rec), sum(rec[s][1] for s in seqs if s in rec)]
        if pairs or est:
            out[key] = summarize(pairs, est, truth, recall)
    return out


def ego_reasons(row: dict, truth: np.ndarray, item: Item) -> list[str]:
    out = []
    if row["ego_tracked_fraction"] < 0.6:
        out.append(f"road texture/lines tracked on only {round(100 * row['ego_tracked_fraction'])}% of steps")
    if float(np.median(truth)) < 2.0:
        out.append("camera car mostly stopped (median speed under 2 m/s)")
    h = row["camera"]["cam_height_m"]
    if h is not None and abs(h - item.true_height) > 0.3:
        out.append(f"recovered camera height {h:.2f} m (true {item.true_height:.2f} m)")
    f = row["camera"]["f"]
    if row["mode"] != "oracle" and abs(f - item.true_f) > 0.15 * item.true_f:
        out.append(f"focal length {f:.0f} px (true {item.true_f:.0f} px)")
    turn = abs(math.degrees(float(item.yaw[-1] - item.yaw[0])))
    if turn > 45:
        out.append(f"turns {turn:.0f} degrees over the sequence")
    return out


# ------------------------------------------------------------------ the run
def run(items: list[Item], variants: list[str], label: str, dataset_meta: dict, calibration: str, clicks: dict) -> None:
    header = provenance.header(" ".join(["python", "scripts/eval_real.py", *sys.argv[1:]]))
    tag = header["git_sha"] + ("-dirty" if header["dirty"] else "")
    raw_dir = BACKEND / "data" / "eval_real" / f"{label}_{tag}"
    raw_dir.mkdir(parents=True, exist_ok=True)
    per: dict[str, dict] = {}  # "<variant>/<mode>" -> accumulated pairs, ego, recall
    seq_rows: list[dict] = []
    calib_fail: dict[str, dict] = {}
    t_start = time.time()
    for item in items:
        clean_corners: tuple = (None, {"failed": True, "most_common_reason": "clean variant not run"})
        kinds = ["clean"] + [v for v in variants if v != "clean" and v in item.variants]
        for kind in kinds:
            t0 = time.time()
            case, info, dets = case_for(item, kind, undistort=False)
            w, h = info["size"]
            cals: list[tuple[realworld.Calibration, Path, dict, Detections, dict]] = []
            if kind == "clean" and calibration == "auto":
                if item.distorted:
                    o_case, o_info, o_dets = case_for(item, kind, undistort=True)
                    cals.append((item.oracle(), o_case, o_info, o_dets, {"source": "oracle (undistorted frames)"}))
                else:
                    cals.append((item.oracle(), case, info, dets, {"source": "oracle"}))
            if kind == "clean":
                if calibration == "ideal":
                    if item.ideal is None:
                        continue
                    pts, how = item.ideal(dets.hood_row)
                    if pts is not None and JITTER["px"]:
                        pts = jitter_clicks(pts, JITTER["px"], item.name)
                        how = how | {"click_jitter_px": JITTER["px"]}
                elif calibration == "manual":
                    if item.name not in clicks:
                        continue
                    c = clicks[item.name]
                    pts, how = c["points"], {"source": "hand-placed", "frame": c.get("frame", 0)}
                elif FINDER["mode"] == "old":
                    pts, how = realistic_points(case, info["n"], dets.hood_row, (w, h), lanefind_v1)
                    how = how | {"finder": "old"}
                else:
                    pts, how = realistic_points(case, info["n"], dets.hood_row, (w, h))
                    if FINDER["mode"] == "hybrid" and pts is not None:
                        lp, lhow = realistic_points(case, info["n"], dets.hood_row, (w, h), lanefind_v1)
                        how = how | {"finder": "hybrid", "lateral": lhow | {"points": lp}}
                clean_corners = (pts, how)
            else:  # the same lane, mapped into this variant's frame
                pts0, how0 = clean_corners
                pts = None if pts0 is None else transform_points(pts0, kind, (w, h), item.size)
                how = dict(how0) | {"from": "clean corners, mapped into this variant"}
                lp0 = (how0.get("lateral") or {}).get("points")
                if lp0 is not None:
                    how["lateral"] = how0["lateral"] | {"points": transform_points(lp0, kind, (w, h), item.size)}
            mode = {"manual": "manual", "ideal": "ideal"}.get(calibration, "realistic")
            if calibration == "ideal" and "NONE" in (how.get("marks") or []):
                mode = "ideal_lowconf"  # one of the lane's mapped boundaries has no paint (a curb or road edge)
            if how.get("low_confidence"):
                mode = "realistic_lowconf"  # scored separately: the corners rest on a curb or road edge
            if pts is not None:
                try:
                    cal = realworld.realistic_calibration(pts, (w, h), lens_hfov((w, h)))
                    cal.mode = mode
                    cals.append((cal, case, info, dets, how))
                except Exception as e:  # noqa: BLE001 - the app would refuse these corners too
                    how = how | {"failed": True, "most_common_reason": f"calibration refused: {e}"}
            if how.get("failed"):
                calib_fail[f"{item.name}/{kind}"] = how
            for cal, c_case, c_info, c_dets, c_how in cals:
                gray = realworld.first_frame(c_case, c_how.get("frame", 0))
                cam = realworld.camera_for(cal, w, h, gray)
                try:
                    m = realworld.measure(c_case, c_info, c_dets, cam, cal)
                    lpts = (c_how.get("lateral") or {}).get("points")
                    if lpts is not None and cal.mode.startswith("realistic"):
                        # hybrid: across-road position from the old finder's corners, along-road from the new one's
                        try:
                            lcal = realworld.realistic_calibration(lpts, (w, h), lens_hfov((w, h)))
                            lgray = realworld.first_frame(c_case, c_how["lateral"].get("frame", 0))
                            lcam = realworld.camera_for(lcal, w, h, lgray)
                            m, dropped = realworld.merge_lateral(
                                m, realworld.measure(c_case, c_info, c_dets, lcam, lcal)
                            )
                            c_how = c_how | {"lateral": {**c_how["lateral"], "dropped_frames": dropped}}
                        except Exception as e:  # noqa: BLE001 - the old corners fail here: the new ones alone
                            c_how = c_how | {"lateral": {**c_how["lateral"], "failed": f"new corners only: {e}"}}
                except Exception as e:  # noqa: BLE001 - recorded as a failure of this sequence
                    seq_rows.append({"seq": item.name, "variant": kind, "mode": cal.mode, "error": str(e)})
                    continue
                gt = item.truth(distorted=item.distorted and c_case == case)
                sc = score(item, gt, m, kind, (w, h), c_info["n"])
                acc = per.setdefault(f"{kind}/{cal.mode}", {"pairs": [], "ego_by_seq": {}, "recall_by_seq": {}})
                acc["pairs"] += sc["pairs"]
                acc["ego_by_seq"][item.name] = [sc["ego"]["est"], sc["ego"]["truth"]]
                acc["recall_by_seq"][item.name] = sc["recall"]
                row = {
                    "seq": item.name,
                    "variant": kind,
                    "mode": cal.mode,
                    "calibration": c_how,
                    "points": [[round(u, 1), round(v, 1)] for u, v in cal.points],
                    "length_m": round(cal.length_m, 3),
                    "camera": m["camera"],
                    "ego_tracked_fraction": round(m["ego_tracked_fraction"], 3),
                    "kbps": c_info["kbps"],
                    "ego_speed": realworld.speed_summary(np.array(sc["ego"]["est"]), np.array(sc["ego"]["truth"])),
                    "pairs": len(sc["pairs"]),
                }
                row["ego_reasons"] = ego_reasons(row, np.array(sc["ego"]["truth"]), item)
                seq_rows.append(row)
                print(json.dumps({k: row[k] for k in ("seq", "variant", "mode", "ego_speed", "pairs")}), flush=True)
            print(f"  {item.name}/{kind}: {time.time() - t0:.0f} s", flush=True)
        (raw_dir / "pairs.json").write_text(realworld.to_json(per))  # checkpoint after each sequence
    payload = {
        **header,
        "kind": "real-world measurement accuracy",
        "label": label,
        "calibration": calibration,
        "dataset": dataset_meta | {"sequences": [i.name for i in items]},
        "method": method_meta(variants),
        "wall_time_s": round(time.time() - t_start),
        "summary": summarize_per(per),
        "sequences": seq_rows,
        "calibration_failures": calib_fail,
        "raw_pairs": str(raw_dir.relative_to(BACKEND.parent)),
    }
    path = provenance.write_results(f"real_{label}", payload, markdown(payload))
    print(f"wrote {path}")


def method_meta(variants: list[str]) -> dict:
    return {
        "variants": variants,
        "oracle_rectangle_m": realworld.ORACLE_RECT,
        "app_lane_width_m": realworld.APP_LANE_WIDTH_M,
        "lens": dict(LENS),
        "finder": FINDER["mode"],
        "lane_width_truth_m": realworld.LANE_W_TRUTH,
        "speed_warmup_frames": realworld.SPEED_WARMUP,
        "match_iou": 0.5,
        "gt_speed": "central difference of labelled world positions over +-0.2 s",
        "crf_clean": degrade.CRF_CLEAN,
        "crf_heavy": degrade.CRF_HEAVY,
        "barrel_k": degrade.BARREL_K,
        "blur_px": degrade.BLUR_PX,
    }


def resummarize(pairs_path: Path, keep: set[str], label: str, source: dict) -> None:
    """Summaries of an earlier run's scored pairs for a subset of sequences (e.g. the baseline split into TUNE/TEST)."""
    header = provenance.header(" ".join(["python", "scripts/eval_real.py", *sys.argv[1:]]))
    per = json.loads(pairs_path.read_text())
    for v in per.values():  # older runs kept the camera-car series per sequence but recall only pooled
        v.setdefault("recall_by_seq", {})
    payload = {
        **header,
        "kind": "real-world measurement accuracy (re-summarised from saved pairs)",
        "label": label,
        "from_pairs": str(pairs_path),
        "source_run": source,
        "dataset": {"sequences": sorted(keep)},
        "summary": summarize_per(per, keep),
        "note": "detection recall is not available per sequence in the source run, so it is left out",
        "sequences": [r for r in source.get("sequences", []) if r.get("seq") in keep],
        "calibration_failures": {
            k: v for k, v in source.get("calibration_failures", {}).items() if k.split("/")[0] in keep
        },
        "wall_time_s": 0,
    }
    path = provenance.write_results(f"real_{label}", payload, markdown(payload))
    print(f"wrote {path}")


def _fmt(v, nd=2):
    return "–" if v is None else f"{v:.{nd}f}" if isinstance(v, float) else str(v)


def markdown(p: dict) -> str:
    m = p["machine"]
    out = [
        f"# Real-world measurement accuracy: {p.get('label', '')}",
        "",
        f"Commit `{p['git_sha']}`{' (dirty)' if p['dirty'] else ''} · {p['created_at']} · {m.get('chip', '')} "
        f"{m.get('memory_gb', '')} GB · `{p['command']}` · {p['wall_time_s']} s",
        "",
        f"Sequences ({len(p['dataset']['sequences'])}): {', '.join(p['dataset']['sequences'])}",
        "",
        "## Summary by variant and calibration",
        "",
        "| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | "
        "Recall ≤40 m |",
        "|---|---|---|---|---|---|---|",
    ]
    for k, s in p["summary"].items():
        out.append(
            f"| {k} | {s.get('sequences', '–')} | {_fmt(s['ego_speed'].get('mae_ms'))} | "
            f"{_fmt(s['ego_speed'].get('median_pct'), 1)} | {_fmt(s['other_speed'].get('mae_ms'))} | "
            f"{_fmt(s['lane']['accuracy'], 3)} (n={s['lane']['n']}) | {_fmt(s['detection_recall_40m']['rate'], 3)} |"
        )
    for k, s in p["summary"].items():
        out += [
            "",
            f"### Position error, {k} (smoothed track; |error| in m, % of range)",
            "",
            "| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | "
            "Lat. median | Lat. p90 |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        for b in s["position"]:
            out.append(
                f"| {b['range']} | {b['n']} | {_fmt(b.get('long_mae_m'))} | {_fmt(b.get('long_median_m'))} | "
                f"{_fmt(b.get('long_p90_m'))} | {_fmt(b.get('long_bias_m'))} | {_fmt(b.get('long_median_pct'), 1)} | "
                f"{_fmt(b.get('lat_mae_m'))} | {_fmt(b.get('lat_median_m'))} | {_fmt(b.get('lat_p90_m'))} |"
            )
    if p.get("calibration_failures"):
        out += ["", "## Automatic lane corners failed (candidates for hand-placed corners)", ""]
        out += [f"- {k}: {v.get('most_common_reason')}" for k, v in p["calibration_failures"].items()]
    rows = [r for r in p.get("sequences", []) if "error" not in r and r["variant"] == "clean"]
    if rows:
        out += ["", "## Ego speed per sequence (clean video)", "", "| Seq | Mode | MAE m/s | Median % | Reasons |"]
        out += ["|---|---|---|---|---|"]
        for r in sorted(rows, key=lambda r: -(r["ego_speed"].get("mae_ms") or 0)):
            out.append(
                f"| {r['seq']} | {r['mode']} | {_fmt(r['ego_speed'].get('mae_ms'))} | "
                f"{_fmt(r['ego_speed'].get('median_pct'), 1)} | {'; '.join(r.get('ego_reasons', [])) or '–'} |"
            )
    errs = [r for r in p.get("sequences", []) if "error" in r]
    if errs:
        out += ["", "## Runs that failed", ""] + [
            f"- {r['seq']}/{r['variant']}/{r['mode']}: {r['error']}" for r in errs
        ]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=["kitti", "av2"], default="kitti")
    ap.add_argument("--root", type=Path)
    ap.add_argument("--split", choices=["tune", "test", "all"], default="all", help="KITTI only")
    ap.add_argument("--seqs", help="comma-separated, overrides --split (KITTI only)")
    ap.add_argument("--variants", help=f"comma-separated subset of {','.join(VARIANTS)}")
    ap.add_argument("--click-jitter", type=float, default=0.0, help="px SD of noise on ideal clicks")
    ap.add_argument("--calibration", choices=["auto", "manual", "ideal"], default="auto",
                    help="auto: found in the picture; manual: kitti_clicks.json; ideal: AV2 HD map")  # fmt: skip
    ap.add_argument(
        "--finder",
        choices=["new", "old", "hybrid"],
        default="new",
        help="automatic corners: new finder, old (v1) finder, or hybrid (old across the road, new along)",
    )
    ap.add_argument("--lens", choices=["camera_type", "app110"], default="camera_type",
                    help="camera_type: the camera-type prior ('other' here); app110: the old fixed lens")  # fmt: skip
    ap.add_argument("--resummarize", type=Path, help="summarise an earlier run's pairs.json for --split instead")
    a = ap.parse_args()
    LENS["mode"] = a.lens
    variants = a.variants.split(",") if a.variants else list(VARIANTS)
    clicks = json.loads(CLICKS.read_text())["sequences"] if CLICKS.is_file() else {}
    FINDER["mode"] = a.finder
    suffix = ("" if a.calibration == "auto" else f"_{a.calibration}") + ("_app110" if a.lens == "app110" else "")
    suffix += "" if a.finder == "new" else f"_{a.finder}finder"
    JITTER["px"] = a.click_jitter
    suffix += f"_jitter{a.click_jitter:g}" if a.click_jitter else ""
    if a.dataset == "av2":
        root = a.root or BACKEND / "data" / "av2" / "val"
        if not (root / "logs.txt").is_file():
            sys.exit("Argoverse 2 is not downloaded: run make av2-download ARGS=--accept-license")
        meta = {"name": "Argoverse 2 Sensor, validation split, first 25 logs (front-centre camera)",
                "license": "CC BY-NC-SA 4.0"}  # fmt: skip
        run(av2_items(root), ["clean"], f"av2{suffix}", meta, a.calibration, clicks)
        return
    split = json.loads(SPLIT.read_text())
    seqs = a.seqs.split(",") if a.seqs else split[a.split] if a.split != "all" else split["tune"] + split["test"]
    seqs = sorted(seqs)
    label = f"kitti_{a.split}{suffix}" if not a.seqs else f"kitti_custom{suffix}"
    if a.resummarize:
        src = a.resummarize.parent.name.removeprefix("kitti_")
        src_results = BACKEND.parent / "results" / f"real_kitti_{src}.json"
        source = json.loads(src_results.read_text()) if src_results.is_file() else {}
        resummarize(a.resummarize, set(seqs), f"{label}_from_{src}", source)
        return
    meta = {"name": "KITTI tracking benchmark, training split", "license": "CC BY-NC-SA 3.0", "split": a.split}
    root = a.root or BACKEND / "data" / "kitti_tracking"
    run(kitti_items(root, seqs), variants, label, meta, a.calibration, clicks)


if __name__ == "__main__":
    main()
