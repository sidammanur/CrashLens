"""The landing hero's dashcam picture for every gap the white car can be dragged to (gap-sweep.json's steps).

At the measured gap the picture is the real footage frame just before B turns (landing/frames, the same frame the
detector saw).
Every other step is a Blender still of the same scenario at that frame (blender/render_gap_stills.py), with B where it
was and A moved along its lane by (gap - measured gap) x A's measured speed at that moment: a longer gap puts A
farther back. B's box on a still is B's mesh projected through the dashcam, so it is on the car by construction.
Same camera, size and gray treatment as the footage frames.

    .venv/bin/python scripts/hero_gap_stills.py            # needs Blender (BLENDER=/path/to/blender to override)
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "backend" / "scripts"))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import cv2  # noqa: E402
from landing_data import SAMPLE, TIMES, footage_frames, footage_index, gray, pose  # noqa: E402

from crashlens.samples import source  # noqa: E402

SWEEP = ROOT / "frontend/public/landing/hero/gap-sweep.json"
OUT_DIR = ROOT / "frontend/public/landing/hero/gap"
OUT = ROOT / "frontend/public/landing/hero/gap-stills.json"
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
QUALITY = 72  # as the footage frames (landing_data.py)


def name(gap: float) -> str:
    return f"g{round(gap * 100):03d}"


def plan() -> dict:
    sweep = json.loads(SWEEP.read_text())
    scene = json.loads((SAMPLE / "scene.json").read_text())
    truth_path = ROOT / "samples" / source("left-turn") / "truth.json"
    truth = json.loads(truth_path.read_text())
    offset = float(scene.get("clip_offset_s") or 0.0) - float(truth.get("clip_offset_s") or 0.0)
    t, fps = sweep["fact_t"], float(scene["fps"])
    a_scene = pose(next(v["track"] for v in scene["vehicles"] if v["id"] == "A"), t)
    a_true = pose(next(v["track"] for v in truth["vehicles"] if v["id"] == "A"), t + offset)
    speed, h = float(a_scene["speed"]), float(a_true["heading"])
    steps = []
    for s in sweep["steps"]:
        if s["measured"]:
            continue
        back = (s["gap_s"] - sweep["measured_gap_s"]) * speed  # metres behind where A really was
        shift = [-back * math.cos(h), -back * math.sin(h)]
        steps.append({"name": name(s["gap_s"]), "gap_s": s["gap_s"], "shift_m": shift})
    steps.append({"name": "control", "gap_s": sweep["measured_gap_s"], "shift_m": [0.0, 0.0]})  # checks the match
    n = footage_index(t, offset, fps)  # the video frame just before B turns; Blender's frames start at 1
    return {"truth": str(truth_path), "fps": int(fps), "frame": n + 1, "video_frame": n,
            "width": 1280, "height": 720, "hfov": 110.0, "samples": 16,
            "a_speed_m_s": round(speed, 3), "fact_t": t, "measured_gap_s": sweep["measured_gap_s"],
            "steps": steps}  # fmt: skip


def main() -> None:
    p = plan()
    with tempfile.TemporaryDirectory(prefix="gap_stills_") as tmp:
        p["out_dir"] = tmp
        (Path(tmp) / "plan.json").write_text(json.dumps(p))
        subprocess.run([BLENDER, "-b", "--python", str(ROOT / "blender/render_gap_stills.py"), "--",
                        str(Path(tmp) / "plan.json")], check=True, stdout=subprocess.DEVNULL)  # fmt: skip
        boxes = json.loads((Path(tmp) / "boxes.json").read_text())
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        steps = []
        for s in p["steps"]:
            img = gray(cv2.imread(str(Path(tmp) / f"{s['name']}.png")))
            if s["name"] == "control":
                control = img
                continue
            cv2.imwrite(str(OUT_DIR / f"{s['name']}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, QUALITY])
            box = boxes[s["name"]]
            steps.append({"gap_s": s["gap_s"], "frame": f"landing/hero/gap/{s['name']}.jpg", "simulated": True,
                          "box": [round(v * 100, 1) for v in box] if box else None})  # fmt: skip
        # the measured gap: the real footage frame (the one "Frame by frame" shows at that time)
        video, _ = footage_frames()
        real = gray(video[p["video_frame"]])
        diff = float(abs(real.astype(int) - control.astype(int)).mean())
        k = min(range(len(TIMES)), key=lambda i: abs(TIMES[i] - p["fact_t"]))
        steps.append({"gap_s": p["measured_gap_s"], "frame": f"landing/frames/f{round(TIMES[k] * 10):02d}.jpg",
                      "simulated": False, "box": [round(v * 100, 1) for v in boxes["control"]]})  # fmt: skip
    steps.sort(key=lambda s: s["gap_s"])
    data = {"source": f"blender/render_gap_stills.py on {source('left-turn')}, frame {p['video_frame']} (scene "
            f"{p['fact_t']} s); A moved by (gap - {p['measured_gap_s']} s) x {p['a_speed_m_s']} m/s",
            "a_speed_m_s": p["a_speed_m_s"], "video_frame": p["video_frame"],
            "render_vs_footage_mean_diff": round(diff, 2), "steps": steps}  # fmt: skip
    OUT.write_text(json.dumps(data, indent=1) + "\n")
    size = sum(f.stat().st_size for f in OUT_DIR.glob("*.jpg"))
    print(f"wrote {len(steps)} steps, {size / 1e6:.2f} MB of stills; real frame vs a zero-shift render: {diff:.2f}")


if __name__ == "__main__":
    main()
