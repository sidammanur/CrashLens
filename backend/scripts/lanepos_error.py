"""Measure the lane-relative position's error on Argoverse 2 (held out) against the HD-map lane boundaries.

  python scripts/lanepos_error.py [--logs N]

For every analysis frame of each AV2 val log: the camera car's lane lines from the paint (pipeline/lanepos.py, the
app's finder), and for every labelled vehicle 3-60 m away its box's bottom centre's fraction across that lane, against
the map's fraction for the vehicle's true position (av2.own_lane / lane_fraction). The camera car's own fraction is
scored the same way. Writes crashlens/fault/lane_error_model.json (bands, per-log bias, frame-to-frame SD and
correlation, outlier rate) with the source, and results/lanepos_error_av2_<sha>.{json,md}.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import cv2  # noqa: E402
import numpy as np  # noqa: E402

from crashlens.evaluation import av2, provenance  # noqa: E402
from crashlens.pipeline import lanepos  # noqa: E402

OUT = BACKEND / "crashlens" / "fault" / "lane_error_model.json"
BANDS = ((0, 10, "0-10 m", 5.0), (10, 20, "10-20 m", 15.0), (20, 40, "20-40 m", 30.0), (40, 1e9, "40+ m", 50.0))
OUTLIER = 0.5  # lanes: a different lane picked, not measurement noise; counted separately


def measure_log(d: Path) -> list[dict]:
    log = av2.load_log(d)
    gt = av2.ground_truth(log, distorted=False)
    W, _ = log.size
    cx = float(log.K[0, 2])
    rows, prev = [], None
    for k, img in enumerate(av2.frames(log, undistort=True)):
        if k >= len(log.t):
            break
        lane, _ = av2.own_lane(log, k)
        if lane is None:
            prev = None
            continue
        pts = lanepos.next_lines(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), prev, None)
        prev = pts
        if pts is None:
            rows.append({"log": d.name, "k": k, "who": "A", "found": False})
            continue
        ta = av2.lane_fraction(lane, float(log.t_es[0]), float(log.t_es[1]))
        if ta is not None:
            rows.append({"log": d.name, "k": k, "who": "A", "found": True, "r": 0.0,
                         "est": lanepos.rel(pts, cx, pts[0][1]), "gt": ta})  # fmt: skip
        for tid, g in gt.items():
            hit = np.nonzero(g["frames"] == k)[0]
            if not hit.size:
                continue
            j = int(hit[0])
            right, fwd = (float(v) for v in g["ego"][j])
            r = math.hypot(right, fwd)
            if not 3.0 <= r <= 60.0 or g["truncated"][j] >= 0.3:
                continue
            x, y = fwd + float(log.t_es[0]), -right + float(log.t_es[1])  # camera ground point -> ego frame
            tb = av2.lane_fraction(lane, x, y)
            if tb is None or abs(tb - 0.5) > 2.5:
                continue
            x1, _, x2, y2 = g["bbox"][j]
            rows.append({"log": d.name, "k": k, "who": str(tid), "found": True, "r": r,
                         "est": lanepos.rel(pts, (x1 + x2) / 2, y2), "gt": tb})  # fmt: skip
    return rows


def model(rows: list[dict]) -> dict:
    found = [x for x in rows if x["found"]]
    bands = []
    for lo, hi, name, c in BANDS:
        sel = [x for x in found if x["who"] != "A" and lo <= x["r"] < hi]
        if name == "0-10 m":
            sel += [x for x in found if x["who"] == "A"]
        err = np.array([x["est"] - x["gt"] for x in sel])
        ok = np.abs(err) <= OUTLIER if err.size else err
        by_log: dict[str, list[float]] = {}
        for x, e, o in zip(sel, err, ok):
            if o:
                by_log.setdefault(x["log"], []).append(float(e))
        bias = {lg: float(np.median(v)) for lg, v in by_log.items() if len(v) >= 5}
        resid = [e - bias[lg] for lg, v in by_log.items() if lg in bias for e in v]
        bands.append({
            "range": name, "centre_m": c, "n": int(err.size),
            "outlier_rate": round(float((~ok).mean()), 4) if err.size else None,
            "sd": round(float(np.std(resid)), 4) if resid else None,
            "bias_rms": round(float(math.sqrt(np.mean(np.square(list(bias.values()))))), 4) if bias else None,
            "bias_by_log": {lg: round(b, 4) for lg, b in bias.items()},
        })  # fmt: skip
        b = bands[-1]
        b["total"] = round(math.hypot(b["sd"] or 0.0, b["bias_rms"] or 0.0), 4)
    # frame-to-frame correlation of the error (same vehicle, consecutive frames, non-outliers)
    key = {(x["log"], x["who"], x["k"]): x["est"] - x["gt"] for x in found}
    pairs = [(e, key[(lg, w, k + 1)]) for (lg, w, k), e in key.items() if (lg, w, k + 1) in key
             and abs(e) <= OUTLIER and abs(key[(lg, w, k + 1)]) <= OUTLIER]  # fmt: skip
    rho = float(np.corrcoef(np.array(pairs).T)[0, 1]) if len(pairs) > 10 else 0.0
    a_rows = [x for x in rows if x["who"] == "A"]
    return {"bands": bands, "rho_per_frame": round(rho, 4), "frame_s": 0.1,
            "lines_found_rate": round(sum(x["found"] for x in a_rows) / max(1, len(a_rows)), 4)}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", type=int, default=0, help="first N logs only (0 = all)")
    a = ap.parse_args()
    header = provenance.header(" ".join(["python", "scripts/lanepos_error.py", *sys.argv[1:]]))
    root = BACKEND / "data" / "av2" / "val"
    logs = sorted(p for p in root.iterdir() if p.is_dir())[: a.logs or None]
    t0, rows = time.time(), []
    for d in logs:
        got = measure_log(d)
        rows += got
        print(d.name, len(got), f"{time.time() - t0:.0f} s", flush=True)
    m = model(rows)
    src = {"dataset": "Argoverse 2 sensor val (held out)", "logs": [d.name for d in logs], "git": header.get("git_sha")}
    OUT.write_text(json.dumps({"_note": "Generated by backend/scripts/lanepos_error.py; do not edit by hand.",
                               "source": src, **m}, indent=1) + "\n")  # fmt: skip
    payload = {**header, "kind": "lane-relative position error (AV2 vs HD map)", **m, "rows": len(rows),
               "wall_time_s": round(time.time() - t0)}  # fmt: skip
    lines = [f"# Lane-relative position error, AV2 val ({len(logs)} logs)", "",
             "| Range | n | Outliers (> 0.5 lane) | Frame SD (lanes) | Per-log bias RMS | Total |",
             "|---|---|---|---|---|---|"]  # fmt: skip
    lines += [
        f"| {b['range']} | {b['n']} | {b['outlier_rate']} | {b['sd']} | {b['bias_rms']} | {b['total']} |"
        for b in m["bands"]
    ]
    lines += [
        "",
        f"Frame-to-frame correlation {m['rho_per_frame']}; lane lines found on {m['lines_found_rate']} of frames.",
    ]
    print(provenance.write_results("lanepos_error_av2", payload, "\n".join(lines) + "\n"))


if __name__ == "__main__":
    main()
