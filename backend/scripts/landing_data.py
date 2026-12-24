"""The public landing page's data, from real sources only (docs/redesign/kit/mockup/website.html draws from it):

- the hero and "Frame by frame": both cars' measured paths and speeds from the shipped left-turn sample (exact clicks),
  mapped onto the hero's road drawing (1 m = 9.52 px; the intersection's centre at x 960, y 200), and B's tracked box
  per frame from its readings;
- the dashcam frames of that sample, 1.0 to 5.0 s every 0.1 s, in gray: scene time t is footage time t + the scene's
  clip_offset_s, so each saved frame is footage frame round((t + clip_offset_s) * fps), the frame the detector saw;
- the hero drawing's cars: both cars' true paths (true_paths), from the clip's truth.json at t + clip_offset_s, with
  the same mapping as the measured paths, so the drawing matches the video; the speeds, gap and verdict stay measured;
- "Wrong driver, 6 times in 3,200": one row per scenario from results/fault_noise_45e2753.json
  (clicked/smooth, scale 1);
- the camera the samples were rendered with (blender/render_dashcam.py), for "Measuring from the lane".

    .venv/bin/python scripts/landing_data.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import cv2  # noqa: E402

from crashlens.pipeline.decode import Video  # noqa: E402
from crashlens.samples import source  # noqa: E402

SAMPLE = ROOT / "frontend/public/samples/left-turn"
RESULTS = ROOT / "results/fault_noise_45e2753.json"
OUT = ROOT / "frontend/public/landing"
PX_PER_M, X0, Y0 = 9.52, 960.0, 200.0  # the hero drawing's scale and the intersection's centre in it
TIMES = [round(1.0 + 0.1 * k, 1) for k in range(41)]  # 1.0 ... 5.0 s
MPH = 2.236936
# blender/render_dashcam.py: MOUNT height, --hfov, and the 88.5 degree rotation (1.5 degrees down)
CAMERA = {"height_m": 1.32, "hfov_deg": 110.0, "pitch_down_deg": 1.5}
LABELS = {  # scenario -> the row's name on the page, in the page's order
    "expanded/red-light-camera-car": "Camera car runs a red", "red-light": "Cross traffic runs a red",
    "expanded/red-light-speeding": "Red light while speeding", "expanded/head-on": "Head-on",
    "left-turn": "Left turn across traffic", "expanded/turn-barely-crosses": "Turn that barely crosses",
    "expanded/left-turn-late": "Late left turn", "rear-end": "Rear-end",
    "expanded/centre-line-barely": "Barely over the center line",
    "expanded/lane-change-camera-car": "Lane change by the camera car",
    "expanded/left-turn-camera-car": "Left turn by the camera car",
    "expanded/rear-end-drift": "Rear-end while drifting",
    "expanded/rear-end-weave": "Rear-end while weaving", "expanded/rear-end-longer-gap": "Rear-end, longer gap",
    "expanded/stop-sign-rolling": "Rolling a stop sign", "lane-change": "Unsafe lane change",
}


def pose(track: list[dict], t: float) -> dict:
    return min(track, key=lambda p: abs(p["t"] - t))


def to_svg(x: float, y: float) -> tuple[float, float]:
    return round(X0 + PX_PER_M * y, 1), round(Y0 + PX_PER_M * x, 1)


def paths() -> list[dict]:
    scene = json.loads((SAMPLE / "scene.json").read_text())
    tracks = {v["id"]: v["track"] for v in scene["vehicles"]}
    out = []
    for t in TIMES:
        a, b = pose(tracks["A"], t), pose(tracks["B"], t)
        ax, ay = to_svg(a["x"], a["y"])
        bx, by = to_svg(b["x"], b["y"])
        heading = (90 - math.degrees(b["heading"])) % 360  # the drawing's angle (A drives along +x)
        out.append({"t": t, "a": [ax, ay], "b": [bx, by], "b_deg": round(heading), "a_mph": round(a["speed"] * MPH),
                    "b_mph": round(b["speed"] * MPH), "b_kind": b.get("kind") or "measured"})  # fmt: skip
    return out


def interp(track: list[dict], t: float) -> dict:
    """x, y and heading at time t, linearly between the two samples around it (heading the short way round)."""
    i = next((k for k, p in enumerate(track) if p["t"] >= t), len(track) - 1)
    if i == 0 or track[i]["t"] <= t:
        return track[i]
    p, q = track[i - 1], track[i]
    k = (t - p["t"]) / (q["t"] - p["t"])
    dh = (q["heading"] - p["heading"] + math.pi) % (2 * math.pi) - math.pi
    return {"x": p["x"] + (q["x"] - p["x"]) * k, "y": p["y"] + (q["y"] - p["y"]) * k, "heading": p["heading"] + dh * k}


def true_paths() -> list[dict]:
    """Where both cars really were at each time: the clip's truth.json at t + clip_offset_s (scene time is footage time
    minus the offset), mapped like paths(). The hero draws these, so the drawing and the video agree."""
    scene = json.loads((SAMPLE / "scene.json").read_text())
    truth = json.loads((ROOT / "samples" / source("left-turn") / "truth.json").read_text())
    offset = float(scene.get("clip_offset_s") or 0.0) - float(truth.get("clip_offset_s") or 0.0)
    tracks = {v["id"]: v["track"] for v in truth["vehicles"]}
    out = []
    for t in TIMES:
        a, b = interp(tracks["A"], t + offset), interp(tracks["B"], t + offset)
        out.append({"t": t, "a": list(to_svg(a["x"], a["y"])), "b": list(to_svg(b["x"], b["y"])),
                    "b_deg": round((90 - math.degrees(b["heading"])) % 360)})  # fmt: skip
    return out


def boxes() -> list[list[float] | None]:
    """B's tracked box per time, or None where B wasn't tracked or its position is only assumed (the box then
    isn't on the car: at 5.0 s it misses its back)."""
    frames = json.loads((SAMPLE / "readings.json").read_text())["frames"]
    scene = json.loads((SAMPLE / "scene.json").read_text())
    track_b = next(v["track"] for v in scene["vehicles"] if v["id"] == "B")
    out = []
    for t in TIMES:
        f = min(frames, key=lambda r: abs(r["t"] - t))
        b = f.get("b") if abs(f["t"] - t) < 0.051 else None
        if (pose(track_b, t).get("kind") or "measured") == "assumed":
            b = None
        out.append([round(v * 100, 1) for v in b] if b else None)
    return out


def trials() -> dict:
    data = json.loads(RESULTS.read_text())
    rows = {r["sample"]: r for r in data["rows"] if r["model"] == "clicked/smooth" and r["scale"] == 1.0}
    if set(rows) != set(LABELS):
        raise SystemExit(f"scenarios differ from the page's list: {sorted(set(rows) ^ set(LABELS))}")
    out = [{"name": LABELS[s], "right": r["correct"], "none": r["abstained"],
            "wrong": r["wrong_driver"] + r["right_driver_wrong_rule"]} for s, r in rows.items()]  # fmt: skip
    order = list(LABELS.values())
    out.sort(key=lambda r: (-r["right"], order.index(r["name"])))
    totals = {k: sum(r[k] for r in out) for k in ("right", "none", "wrong")}
    return {"source": f"results/{RESULTS.name} (clicked/smooth, scale 1)", "rows": out, "totals": totals}


def footage_index(t: float, offset: float, fps: float) -> int:
    """The footage frame at scene time t: the pipeline read source frame round((t + clip_offset_s) * fps)."""
    return round((t + offset) * fps)


def gray(img):
    """The page's treatment: 960 x 540, gray."""
    return cv2.cvtColor(cv2.cvtColor(cv2.resize(img, (960, 540), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY),
                        cv2.COLOR_GRAY2BGR)  # fmt: skip


def footage_frames(path: Path = SAMPLE / "footage.mp4") -> tuple[list, float]:
    """Every frame of the footage, decoded frame-exactly (no seeking), and its frame rate."""
    cap = Video(str(path))
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    out = []
    while True:
        ok, img = cap.read()
        if not ok:
            break
        out.append(img)
    cap.release()
    return out, fps


def frames() -> list[str]:
    offset = float(json.loads((SAMPLE / "scene.json").read_text()).get("clip_offset_s") or 0.0)
    video, fps = footage_frames()
    names = []
    (OUT / "frames").mkdir(parents=True, exist_ok=True)
    for t in TIMES:
        n = footage_index(t, offset, fps)
        if not 0 <= n < len(video):
            raise SystemExit(f"no footage frame {n} for {t} s")
        name = f"f{round(t * 10):02d}.jpg"
        cv2.imwrite(str(OUT / "frames" / name), gray(video[n]), [cv2.IMWRITE_JPEG_QUALITY, 72])
        names.append(f"landing/frames/{name}")
    return names


def build(write_frames: bool = True) -> dict:
    names = frames() if write_frames else [f"landing/frames/f{round(t * 10):02d}.jpg" for t in TIMES]
    return {"source": "frontend/public/samples/left-turn (exact clicks) and " + RESULTS.name,
            "times": TIMES, "frames": names, "paths": paths(), "true_paths": true_paths(), "boxes": boxes(),
            "trials": trials(),
            "camera": CAMERA}  # fmt: skip


if __name__ == "__main__":
    data = build()
    (OUT / "data.json").write_text(json.dumps(data, indent=1) + "\n")
    print("wrote", OUT / "data.json", "totals", data["trials"]["totals"])
