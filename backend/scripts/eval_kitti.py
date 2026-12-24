"""Own-speed error of the CrashLens pipeline against KITTI raw OXTS (GPS/IMU) forward speed.

For each drive in validation/kitti_drives.json: encode the left colour frames as a video, place the four
calibration points from KITTI's camera calibration (a flat-road rectangle ahead of a level camera 1.65 m up),
run the pipeline's own-motion estimator, and compare with OXTS forward speed frame by frame. The first second
is skipped (the smoother extrapolates there). Writes results/eval_kitti_<sha>.json and .md.

  python scripts/eval_kitti.py [--root backend/data/kitti] [--max-seconds 60]
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import numpy as np  # noqa: E402

from crashlens.evaluation import kitti, metrics, provenance  # noqa: E402
from crashlens.evaluation.ego import ego_speed_series  # noqa: E402

MANIFEST = BACKEND.parent / "validation" / "kitti_drives.json"
RECT_W, NEAR, FAR = 3.5, 8.0, 20.0


def evaluate_drive(root: Path, entry: dict, max_seconds: float, cam_height: float, pitch_deg: float) -> dict:
    drive = kitti.load_drive(root, entry["drive"])
    pts = kitti.ground_points(drive.P, cam_height, RECT_W, NEAR, FAR, pitch_deg)
    with tempfile.TemporaryDirectory() as tmp:
        video = Path(tmp) / "drive.mp4"
        kitti.write_video(drive, video)
        dur = min(max_seconds, float(drive.t[-1]))
        est = ego_speed_series(video, pts, RECT_W, FAR - NEAR, duration=dur, out_fps=10)
    keep = est["t"] >= 1.0
    truth = np.interp(est["t"][keep], drive.t, drive.speed)
    row = {
        "clip": entry["drive"],
        "source": "kitti",
        "conditions": entry.get("conditions", {}),
        "seconds": round(dur, 1),
        "tracked_fraction": round(est["tracked_fraction"], 2),
        **metrics.speed_errors(est["speed"][keep], truth),
    }
    notes = [entry["note"]] if entry.get("note") else []
    if est["tracked_fraction"] < 0.6:
        notes.append(f"road texture tracked on only {round(100 * est['tracked_fraction'])}% of steps")
    row["reason"] = "; ".join(notes)
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=BACKEND / "data" / "kitti")
    ap.add_argument("--max-seconds", type=float, default=60.0)
    ap.add_argument("--cam-height", type=float, default=kitti.CAMERA_HEIGHT_M)
    ap.add_argument("--pitch-deg", type=float, default=0.0)
    ap.add_argument("--manifest", type=Path, default=MANIFEST)
    a = ap.parse_args()
    header = provenance.header(" ".join(["python", "scripts/eval_kitti.py", *sys.argv[1:]]))
    entries = json.loads(a.manifest.read_text())["drives"]
    rows = []
    for e in entries:
        try:
            rows.append(evaluate_drive(a.root, e, a.max_seconds, a.cam_height, a.pitch_deg))
        except FileNotFoundError as err:
            sys.exit(f"{e['drive']}: data missing ({err}). Run scripts/kitti_download.py --accept-license first.")
        print(json.dumps(rows[-1]))
    summary = metrics.summarize(rows)
    payload = {
        **header,
        "kind": "own-speed vs KITTI OXTS",
        "rows": rows,
        "summary": summary,
        "method": {
            "rect_width_m": RECT_W,
            "near_m": NEAR,
            "far_m": FAR,
            "cam_height_m": a.cam_height,
            "pitch_deg": a.pitch_deg,
            "skip_first_s": 1.0,
        },
    }
    path = provenance.write_results(
        "eval_kitti", payload, metrics.markdown_table("Own-speed error vs KITTI OXTS", header, rows, summary)
    )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
