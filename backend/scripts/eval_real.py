"""Real-world measurement accuracy of the CrashLens pipeline on a labelled driving dataset.

  python scripts/eval_real.py --dataset kitti                       # all 21 KITTI tracking training sequences
  python scripts/eval_real.py --dataset kitti --seqs 0000,0004 --variants clean

For every sequence and video variant (clean, then the dashcam degradations): encode the frames as H.264, extract
10-fps analysis frames with the app's extractor, detect and track with the app's detector, then measure with an
ORACLE calibration (true intrinsics and height; clean video only) and a REALISTIC one (lane corners found in the
picture and snapped by the app, the app's default lane width and lens). Scores:
  * camera-car speed vs OXTS forward speed (first second of the sequence skipped: the smoother is warming up)
  * each matched vehicle's position (longitudinal and lateral, in the camera car's frame) vs its 3D label, by range
  * its ground speed vs the speed from consecutive labels (+-0.2 s), first second of each track skipped
  * its lane relative to the camera car (labelled lateral offset / 3.5 m) on straight stretches within 40 m
Writes results/real_kitti_<sha>.json and .md (summaries) and backend/data/eval_real/kitti_<sha>/ (every scored
pair, gitignored; the noise sweep reads it). Videos and frames are made in a temporary folder that is removed when
each variant is done; nothing derived from the dataset is written into the repository.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from crashlens.evaluation import degrade, lanefind, provenance, realworld  # noqa: E402
from crashlens.evaluation import kitti_tracking as kt  # noqa: E402

CLICKS = BACKEND.parent / "validation" / "kitti_clicks.json"  # hand-placed corners, if the user adds any
VARIANTS = ("clean", "h264_heavy", "scale_0.67", "scale_0.44", "barrel", "fps_half", "motion_blur")
LANE_RANGE_M = 40.0
STRAIGHT_DEG = 3.0  # camera-car heading change over +-1 s below which a stretch counts as straight


def yaw(seq: kt.Sequence) -> np.ndarray:
    return np.unwrap(np.arctan2(seq.poses[:, 1, 2], seq.poses[:, 0, 2]))  # camera z axis (forward) in the world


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


def app_rejects(cal: realworld.Calibration, case_dir: Path, k: int, size) -> str | None:
    """What the app's calibration screen would tell the user to fix: an implausible camera height, or one near the
    edge of the plausible range for a car (reconstruct.solve_camera's warnings). None if it accepts the corners."""
    cam = realworld.camera_for(cal, *size, realworld.first_gray(case_dir, k))
    bad = [w for w in cam.warnings if "camera height" in w.lower() or "could not be recovered" in w.lower()]
    return bad[0] if bad else None


def transform_points(pts, kind: str, size: tuple[int, int], orig: tuple[int, int]) -> list:
    if kind.startswith("scale_"):
        s = size[0] / orig[0]
        return [[u * s, v * s] for u, v in pts]
    if kind == "barrel":
        return degrade.distort_points(np.array(pts, float), *orig).tolist()
    return [list(p) for p in pts]


def realistic_points(case_dir: Path, seq: str, n: int, hood_row, clicks: dict, size) -> tuple[list | None, dict]:
    if seq in clicks:
        return clicks[seq]["points"], {"source": "hand-placed", "frame": clicks[seq].get("frame", 0)}
    reasons, found = [], []
    for k in range(0, n, 20):  # one try every 2 s
        g = realworld.first_gray(case_dir, k)
        if g is None:
            break
        f = lanefind.propose(g, hood_row)
        if f.ok:
            found.append((f, k))
        else:
            reasons.append(f.reason)
    # Most corners on paint first, then most paint; the first the app accepts without a height warning is used.
    for f, k in sorted(found, key=lambda fk: (-fk[0].snapped, -min(fk[0].support_px), fk[1])):
        try:
            cal = realworld.realistic_calibration(f.points, size)
        except Exception as e:  # noqa: BLE001 - the app refuses these corners
            reasons.append(f"calibration refused: {e}")
            continue
        why = app_rejects(cal, case_dir, k, size)
        if why is None:
            return f.points, {"source": "automatic", "frame": k, "snapped": f.snapped}
        reasons.append(f"the app would warn: {why}")
    common = max(set(reasons), key=reasons.count) if reasons else "no frames"
    return None, {"source": "automatic", "failed": True, "tries": len(reasons), "most_common_reason": common}


def score(seq: kt.Sequence, gt: dict, m: dict, kind: str, size, n: int) -> dict:
    orig = seq.size
    yw = yaw(seq)
    pairs, recall_hits, recall_all = [], 0, 0
    gt_by_frame: dict[int, list] = {}
    for tid, g in gt.items():
        for j, k in enumerate(g["frames"]):
            gt_by_frame.setdefault(int(k), []).append((tid, j))
    for k in range(min(n, len(seq.frames))):
        est = [(tid, tuple(tr["frames"][k]["bbox"])) for tid, tr in m["tracks"].items() if k in tr["frames"]]
        gl = gt_by_frame.get(k, [])
        gboxes = [(f"{tid}:{j}", transform_box(gt[tid]["bbox"][j], kind, size, orig)) for tid, j in gl]
        matched = realworld.match(est, gboxes)
        hit = {g for _, g in matched}
        for tid, j in gl:
            g = gt[tid]
            if math.hypot(*g["ego"][j]) <= LANE_RANGE_M and g["truncated"][j] < 0.3 and g["occluded"][j] <= 1:
                recall_all += 1
                recall_hits += f"{tid}:{j}" in hit
        for e_id, g_id in matched:
            tid, j = (int(v) for v in g_id.split(":"))
            g, tr = gt[tid], m["tracks"][e_id]
            fr = tr["frames"][k]
            straight = 10 <= k < len(yw) - 10 and abs(math.degrees(yw[k + 10] - yw[k - 10])) < STRAIGHT_DEG
            pairs.append(
                {
                    "seq": seq.name,
                    "k": k,
                    "gt_track": tid,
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
    ks = np.arange(10, min(n, len(seq.ego_speed)))
    ego = {"est": m["ego_speed"][ks].tolist(), "truth": seq.ego_speed[ks].tolist()}
    return {"pairs": pairs, "recall": [recall_hits, recall_all], "ego": ego}


def summarize(pairs: list[dict], ego_est, ego_truth, recall) -> dict:
    sp = [p for p in pairs if p["gt_speed"] is not None and p["age"] >= realworld.SPEED_WARMUP]
    lane = [p for p in pairs if p["straight"] and math.hypot(*p["gt"]) <= LANE_RANGE_M]
    lw = realworld.LANE_W_TRUTH
    lane_ok = [realworld.lane_of(p["est"][0], lw) == realworld.lane_of(p["gt"][0], lw) for p in lane]
    return {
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


def ego_reasons(row: dict, truth: np.ndarray, seq: kt.Sequence) -> list[str]:
    out = []
    if row["ego_tracked_fraction"] < 0.6:
        out.append(f"road texture/lines tracked on only {round(100 * row['ego_tracked_fraction'])}% of steps")
    if float(np.median(truth)) < 2.0:
        out.append("camera car mostly stopped (median speed under 2 m/s)")
    h = row["camera"]["cam_height_m"]
    if h is not None and abs(h - kt.CAMERA_HEIGHT_M) > 0.3:
        out.append(f"recovered camera height {h:.2f} m (true {kt.CAMERA_HEIGHT_M} m)")
    turn = abs(math.degrees(float(yaw(seq)[-1] - yaw(seq)[0])))
    if turn > 45:
        out.append(f"turns {turn:.0f} degrees over the sequence")
    return out


def run_kitti(a) -> None:
    root = a.root or BACKEND / "data" / "kitti_tracking"
    seqs = a.seqs.split(",") if a.seqs else [f"{i:04d}" for i in range(21)]
    variants = a.variants.split(",") if a.variants else list(VARIANTS)
    clicks = json.loads(CLICKS.read_text())["sequences"] if CLICKS.is_file() else {}
    header = provenance.header(" ".join(["python", "scripts/eval_real.py", *sys.argv[1:]]))
    tag = header["git_sha"] + ("-dirty" if header["dirty"] else "")
    raw_dir = BACKEND / "data" / "eval_real" / f"kitti_{tag}"
    raw_dir.mkdir(parents=True, exist_ok=True)
    per: dict[str, dict] = {}  # "<variant>/<mode>" -> accumulated pairs, ego, recall
    seq_rows: list[dict] = []
    calib_fail: dict[str, dict] = {}
    t_start = time.time()
    for s in seqs:
        seq = kt.load_sequence(root, s)
        gt = kt.ground_truth_tracks(seq)
        frames = [cv2.imread(str(p)) for p in seq.frames]
        clean_corners: tuple = (None, {"failed": True, "most_common_reason": "clean variant not run"})
        for kind in ["clean"] + [v for v in variants if v != "clean"]:  # clean first: its corners are reused
            t0 = time.time()
            with tempfile.TemporaryDirectory(prefix=f"crashlens_eval_{s}_{kind}_") as tmp:
                case = Path(tmp)
                info = realworld.prepare_case(frames, kt.FPS, kind, case)
                dets = realworld.detect(case)
                w, h = info["size"]
                cals = []
                if kind == "clean":
                    cals.append(realworld.oracle_calibration(seq.P2, seq.size, kt.CAMERA_HEIGHT_M))
                if kind == "clean":
                    pts, how = realistic_points(case, s, info["n"], dets.hood_row, clicks, (w, h))
                    clean_corners = (pts, how)
                else:  # the same lane the user clicked on the clean video, mapped into this variant's frame
                    pts0, how0 = clean_corners
                    pts = None if pts0 is None else transform_points(pts0, kind, (w, h), seq.size)
                    how = dict(how0) | {"from": "clean corners, mapped into this variant"}
                    auto = realistic_points(case, s, info["n"], dets.hood_row, {}, (w, h))[1]
                    how["automatic_on_this_variant"] = "found" if not auto.get("failed") else auto["most_common_reason"]
                if pts is not None:
                    try:
                        cals.append(realworld.realistic_calibration(pts, (w, h)))
                    except Exception as e:  # noqa: BLE001 - the app would refuse these corners too
                        how = how | {"failed": True, "most_common_reason": f"calibration refused: {e}"}
                if how.get("failed"):
                    calib_fail[f"{s}/{kind}"] = how
                for cal in cals:
                    gray = realworld.first_gray(case, how.get("frame", 0) if cal.mode == "realistic" else 0)
                    cam = realworld.camera_for(cal, w, h, gray)
                    try:
                        m = realworld.measure(case, info, dets, cam, cal)
                    except Exception as e:  # noqa: BLE001 - recorded as a failure of this sequence
                        seq_rows.append({"seq": s, "variant": kind, "mode": cal.mode, "error": str(e)})
                        continue
                    sc = score(seq, gt, m, kind, (w, h), info["n"])
                    key = f"{kind}/{cal.mode}"
                    acc = per.setdefault(
                        key, {"pairs": [], "ego_est": [], "ego_truth": [], "ego_by_seq": {}, "recall": [0, 0]}
                    )
                    acc["pairs"] += sc["pairs"]
                    acc["ego_est"] += sc["ego"]["est"]
                    acc["ego_truth"] += sc["ego"]["truth"]
                    acc["ego_by_seq"][s] = [sc["ego"]["est"], sc["ego"]["truth"]]
                    acc["recall"] = [acc["recall"][0] + sc["recall"][0], acc["recall"][1] + sc["recall"][1]]
                    row = {
                        "seq": s,
                        "variant": kind,
                        "mode": cal.mode,
                        "calibration": how if cal.mode == "realistic" else {"source": "oracle"},
                        "points": [[round(u, 1), round(v, 1)] for u, v in cal.points],
                        "length_m": round(cal.length_m, 3),
                        "camera": m["camera"],
                        "ego_tracked_fraction": round(m["ego_tracked_fraction"], 3),
                        "kbps": info["kbps"],
                        "ego_speed": realworld.speed_summary(np.array(sc["ego"]["est"]), np.array(sc["ego"]["truth"])),
                        "pairs": len(sc["pairs"]),
                    }
                    row["ego_reasons"] = ego_reasons(row, np.array(sc["ego"]["truth"]), seq)
                    seq_rows.append(row)
                    print(json.dumps({k: row[k] for k in ("seq", "variant", "mode", "ego_speed", "pairs")}), flush=True)
            print(f"  {s}/{kind}: {time.time() - t0:.0f} s", flush=True)
        (raw_dir / "pairs.json").write_text(realworld.to_json(per))  # checkpoint after each sequence
    summary = {k: summarize(v["pairs"], v["ego_est"], v["ego_truth"], v["recall"]) for k, v in per.items()}
    payload = {
        **header,
        "kind": "real-world measurement accuracy",
        "dataset": {
            "name": "KITTI tracking benchmark, training split",
            "files": "data_tracking_image_2.zip, data_tracking_label_2.zip, data_tracking_calib.zip, "
            "data_tracking_oxts.zip (https://www.cvlibs.net/datasets/kitti/eval_tracking.php)",
            "license": "CC BY-NC-SA 3.0",
            "sequences": seqs,
        },
        "method": {
            "variants": variants,
            "oracle_rectangle_m": realworld.ORACLE_RECT,
            "app_lane_width_m": realworld.APP_LANE_WIDTH_M,
            "app_hfov_deg": realworld.APP_HFOV_DEG,
            "lane_width_truth_m": realworld.LANE_W_TRUTH,
            "speed_warmup_frames": realworld.SPEED_WARMUP,
            "match_iou": 0.5,
            "gt_speed": "central difference of labelled world positions over +-2 frames (0.4 s)",
            "crf_clean": degrade.CRF_CLEAN,
            "crf_heavy": degrade.CRF_HEAVY,
            "barrel_k": degrade.BARREL_K,
            "blur_px": degrade.BLUR_PX,
        },
        "wall_time_s": round(time.time() - t_start),
        "summary": summary,
        "sequences": seq_rows,
        "calibration_failures": calib_fail,
        "raw_pairs": str(raw_dir.relative_to(BACKEND.parent)),
    }
    path = provenance.write_results("real_kitti", payload, markdown(payload))
    print(f"wrote {path}")


def _fmt(v, nd=2):
    return "–" if v is None else f"{v:.{nd}f}" if isinstance(v, float) else str(v)


def markdown(p: dict) -> str:
    m = p["machine"]
    out = [
        "# Real-world measurement accuracy: KITTI tracking (training, 21 sequences)",
        "",
        f"Commit `{p['git_sha']}`{' (dirty)' if p['dirty'] else ''} · {p['created_at']} · {m.get('chip', '')} "
        f"{m.get('memory_gb', '')} GB · `{p['command']}` · {p['wall_time_s']} s",
        "",
        f"Dataset: {p['dataset']['name']} ({p['dataset']['license']}).",
        "",
        "## Summary by variant and calibration",
        "",
        "| Variant / calibration | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | "
        "Recall ≤40 m |",
        "|---|---|---|---|---|---|",
    ]
    for k, s in p["summary"].items():
        out.append(
            f"| {k} | {_fmt(s['ego_speed'].get('mae_ms'))} | {_fmt(s['ego_speed'].get('median_pct'), 1)} | "
            f"{_fmt(s['other_speed'].get('mae_ms'))} | {_fmt(s['lane']['accuracy'], 3)} (n={s['lane']['n']}) | "
            f"{_fmt(s['detection_recall_40m']['rate'], 3)} |"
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
    if p["calibration_failures"]:
        out += ["", "## Automatic lane corners failed (candidates for hand-placed corners)", ""]
        out += [f"- {k}: {v.get('most_common_reason')}" for k, v in p["calibration_failures"].items()]
    rows = [r for r in p["sequences"] if "error" not in r and r["variant"] == "clean"]
    out += ["", "## Ego speed per sequence (clean video)", "", "| Seq | Mode | MAE m/s | Median % | Reasons |"]
    out += ["|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -(r["ego_speed"].get("mae_ms") or 0)):
        out.append(
            f"| {r['seq']} | {r['mode']} | {_fmt(r['ego_speed'].get('mae_ms'))} | "
            f"{_fmt(r['ego_speed'].get('median_pct'), 1)} | {'; '.join(r['ego_reasons']) or '–'} |"
        )
    errs = [r for r in p["sequences"] if "error" in r]
    if errs:
        out += ["", "## Runs that failed", ""] + [
            f"- {r['seq']}/{r['variant']}/{r['mode']}: {r['error']}" for r in errs
        ]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=["kitti", "av2"], default="kitti")
    ap.add_argument("--root", type=Path)
    ap.add_argument("--seqs", help="comma-separated, e.g. 0000,0004 (default: all)")
    ap.add_argument("--variants", help=f"comma-separated subset of {','.join(VARIANTS)}")
    a = ap.parse_args()
    if a.dataset == "av2":
        print("Argoverse 2: not downloaded yet (waiting for the owner's OK on the download size); skipping.")
        return
    run_kitti(a)


if __name__ == "__main__":
    main()
