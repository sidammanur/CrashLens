"""Own-speed error of the CrashLens pipeline against an OBD-II speed log recorded during the same drive.

1. Record a drive with the dashcam and a Bluetooth OBD-II logger (a passenger runs the app; drive normally).
2. Analyse the clip in the app (`make dev`: upload, confirm a moment, calibrate) and note the case id.
3. Add an entry to validation/obd_manifest.json (see validation/obd_manifest.example.json):
     {"clip": "...", "case_id": "...", "log": "path/to/log.csv",
      "sync": {"video_t": 3.2, "log_t": 41.7},      # one event seen in both, or "offset_s": log time at video t=0
      "conditions": {"light": "day", "surface": "dry", "road": "city"}, "note": "..."}
4. python scripts/eval_obd.py [--manifest validation/obd_manifest.json]

Compares the reconstructed speed of vehicle A (the camera car) with the OBD speed at the same video times, up to
0.3 s before the analysed impact moment. Writes results/eval_obd_<sha>.json and .md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import numpy as np  # noqa: E402

from crashlens.evaluation import metrics, obd, provenance  # noqa: E402

MANIFEST = BACKEND.parent / "validation" / "obd_manifest.json"


def evaluate_entry(entry: dict, data_dir: Path) -> dict:
    scene_path = Path(entry["scene"]) if entry.get("scene") else data_dir / "cases" / entry["case_id"] / "scene.json"
    scene = json.loads(scene_path.read_text())
    track = scene["vehicles"][0]["track"]
    cut = scene["impact"]["t"] - 0.3
    pts = [p for p in track if p["t"] <= cut]
    times = np.array([p["t"] for p in pts]) + scene["clip_offset_s"]
    est = np.array([p["speed"] for p in pts])
    log_t, log_v = obd.load_log(Path(entry["log"]), entry.get("time_col"), entry.get("speed_col"), entry.get("units"))
    sync = (entry["sync"]["video_t"], entry["sync"]["log_t"]) if "sync" in entry else None
    vt = obd.to_video_time(log_t, offset_s=entry.get("offset_s"), sync=sync)
    truth = obd.speed_at(vt, log_v, times)
    row = {
        "clip": entry["clip"],
        "source": "obd",
        "conditions": entry.get("conditions", {}),
        "alignment": "sync event" if sync else "clock offset",
        **metrics.speed_errors(est, truth),
        "reason": entry.get("note", ""),
    }
    if row["n"] == 0:
        row["reason"] = "log does not cover the analysed window (check the alignment)"
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=Path, default=MANIFEST)
    ap.add_argument("--data-dir", type=Path, default=BACKEND / "data")
    a = ap.parse_args()
    if not a.manifest.is_file():
        sys.exit(f"no manifest at {a.manifest}: copy validation/obd_manifest.example.json and fill in your drives")
    header = provenance.header(" ".join(["python", "scripts/eval_obd.py", *sys.argv[1:]]))
    rows = [evaluate_entry(e, a.data_dir) for e in json.loads(a.manifest.read_text())["clips"]]
    for r in rows:
        print(json.dumps(r))
    summary = metrics.summarize(rows)
    payload = {**header, "kind": "own-speed vs OBD-II", "rows": rows, "summary": summary}
    path = provenance.write_results(
        "eval_obd", payload, metrics.markdown_table("Own-speed error vs OBD-II", header, rows, summary)
    )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
