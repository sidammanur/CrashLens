"""Score the real pipeline against ground truth on the Blender-rendered dashcam samples.

For each samples/<name>/ (dashcam.mp4 + truth.json) this drives the actual API in-process (upload -> ingest ->
confirm impact -> frames -> YOLO detection -> calibration -> reconstruction -> facts -> verdict), with the four
calibration clicks computed from the known render camera (plus optional pixel noise, like a real user's clicks).
It then compares speeds, the other vehicle's relative position, the impact time and the verdict with the truth.

Run:  backend/.venv/bin/python backend/scripts/eval_samples.py [name ...] [--noise 1.5] [--seed 1]
Writes samples/<name>/eval.json and prints a summary table.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

# Must match blender/render_dashcam.py
MOUNT = (0.9, 0.0, 1.32)
PITCH_DOWN_DEG = 1.5
HFOV_DEG = 110.0
WIDTH, HEIGHT = 1280, 720
DASH_CYCLE = 3.05 + 9.14
EXTENT = 260.0


def project(P: np.ndarray, cam: np.ndarray, heading: float) -> tuple[float, float]:
    """World point -> pixel for the dashcam on a car at heading `heading`."""
    p = math.radians(PITCH_DOWN_DEG)
    fwd_h = np.array([math.cos(heading), math.sin(heading), 0.0])
    right = np.array([math.sin(heading), -math.cos(heading), 0.0])
    f = fwd_h * math.cos(p) + np.array([0, 0, -math.sin(p)])
    up = np.cross(right, f)
    d = P - cam
    xc, yc, zc = d @ right, d @ up, d @ f
    foc = (WIDTH / 2) / math.tan(math.radians(HFOV_DEG) / 2)
    return WIDTH / 2 + foc * xc / zc, HEIGHT / 2 - foc * yc / zc


def interp_pose(track: list[dict], t: float) -> dict:
    ts = np.array([p["t"] for p in track])
    return {k: float(np.interp(t, ts, [p[k] for p in track])) for k in ("x", "y", "heading", "speed")}


def clicks(truth: dict, t0: float, rng: np.random.Generator, noise: float) -> tuple[list[list[float]], float, float]:
    """The lane rectangle a user would click on the first extracted frame: A's lane lines from the start of the
    nearest dash to the start of the next one (one 12.19 m cycle)."""
    a = interp_pose(truth["vehicles"][0]["track"], t0)
    lw = truth["road"]["lane_width_m"]
    lane = math.floor(a["x"] / lw)  # A's lane index on the northbound side
    left, right = lane * lw, (lane + 1) * lw
    cam = np.array([a["x"] + MOUNT[0] * math.cos(a["heading"]), a["y"] + MOUNT[0] * math.sin(a["heading"]), MOUNT[2]])
    y0 = -EXTENT + DASH_CYCLE * math.ceil((cam[1] + 3.0 + EXTENT) / DASH_CYCLE)  # nearest dash start in view
    corners = [(left, y0), (right, y0), (right, y0 + DASH_CYCLE), (left, y0 + DASH_CYCLE)]
    pts = []
    for x, y in corners:
        u, v = project(np.array([x, y, 0.0]), cam, a["heading"])
        pts.append([float(u + rng.normal(0, noise)), float(v + rng.normal(0, noise))])
    return pts, right - left, DASH_CYCLE


def rel_frame(ax, ay, ah, bx, by) -> tuple[float, float]:
    dx, dy = bx - ax, by - ay
    return dx * math.sin(ah) - dy * math.cos(ah), dx * math.cos(ah) + dy * math.sin(ah)  # (right, forward)


def evaluate(name: str, noise: float, seed: int) -> dict:
    from fastapi.testclient import TestClient

    from crashlens import store
    from crashlens.api import app

    sample = ROOT / "samples" / name
    truth = json.loads((sample / "truth.json").read_text())
    meta = truth["meta"]
    client = TestClient(app)
    with open(sample / "dashcam.mp4", "rb") as fh:
        r = client.post("/cases", files={"video": ("dashcam.mp4", fh, "video/mp4")},
                        data={"location_type": meta["location_type"], "posted_limit_mph": str(meta["posted_limit_mph"]),
                              "user_vehicle": "A", "description": meta["title"]})
    r.raise_for_status()
    case = r.json()["case_id"]
    st = client.get(f"/cases/{case}/status").json()
    assert st["stage"] == "awaiting_impact", st
    info = client.get(f"/cases/{case}/video-info").json()
    auto_t = info["impact"]["auto_t"]
    r = client.post(f"/cases/{case}/impact", json={"t": auto_t if auto_t is not None else truth["impact"]["t"]})
    r.raise_for_status()
    st = client.get(f"/cases/{case}/status").json()
    assert st["stage"] == "awaiting_calibration", st
    frames = client.get(f"/cases/{case}/frames-info").json()
    dets = client.get(f"/cases/{case}/detections").json()
    rng = np.random.default_rng(seed)
    pts, w, length = clicks(truth, frames["clip_start_s"], rng, noise)
    r = client.post(f"/cases/{case}/calibration", json={"points": pts, "width_m": w, "length_m": length, "other": None})
    r.raise_for_status()
    st = client.get(f"/cases/{case}/status").json()
    out: dict = {"sample": name, "case_id": case, "auto_impact_t": auto_t, "truth_impact_t": truth["impact"]["t"],
                 "status": st, "vehicle_tracks": len(dets["tracks"]), "click_noise_px": noise}
    if st["stage"] != "done":
        return out
    scene = client.get(f"/cases/{case}/scene").json()
    verdict = client.get(f"/cases/{case}/verdict").json()
    recon = client.get(f"/cases/{case}/recon").json()
    off = frames["clip_start_s"]
    ta, tb = truth["vehicles"][0]["track"], truth["vehicles"][1]["track"]
    ra, rb = scene["vehicles"][0]["track"], scene["vehicles"][1]["track"]
    t_imp_true = truth["impact"]["t"] - off
    sa, sb, pos = [], [], []
    for p in ra:
        t = p["t"]
        if t > t_imp_true - 0.3:
            break
        q = interp_pose(ta, t + off)
        sa.append(abs(p["speed"] - q["speed"]))
        rp = interp_pose(rb, t)
        qb = interp_pose(tb, t + off)
        # relative position of B in A's frame, reconstruction vs truth (alignment-invariant)
        rr = rel_frame(p["x"], p["y"], p["heading"], rp["x"], rp["y"])
        tr = rel_frame(q["x"], q["y"], q["heading"], qb["x"], qb["y"])
        dist = math.hypot(*tr)
        if dist < 60:  # only where B is reasonably in view
            pos.append(math.hypot(rr[0] - tr[0], rr[1] - tr[1]))
            sb.append(abs(rp["speed"] - qb["speed"]))
    a_true = float(np.mean([interp_pose(ta, p["t"] + off)["speed"] for p in ra if p["t"] < t_imp_true - 0.3]))
    out.update({
        "camera_height_m": recon["camera_height_m"], "focal_px": recon["focal_px"], "focal_source": recon["focal_source"],
        "true_focal_px": round((WIDTH / 2) / math.tan(math.radians(HFOV_DEG) / 2), 1),
        "ego_frames_ok": f"{recon['ego_frames_ok']}/{recon['ego_frames_total']}",
        "a_speed_mae_ms": round(float(np.mean(sa)), 2), "a_speed_err_pct": round(100 * float(np.mean(sa)) / a_true, 1),
        "b_speed_mae_ms": round(float(np.mean(sb)), 2) if sb else None,
        "b_rel_pos_err_m": {"median": round(float(np.median(pos)), 2), "p90": round(float(np.percentile(pos, 90)), 2)} if pos else None,
        "impact_t_err_s": round(scene["impact"]["t"] - t_imp_true, 2), "impact_type": scene["impact"]["type"],
        "truth_impact_type": truth["impact"]["type"],
        "split": verdict["split"], "fired": [(f["rule_id"], f["charges"], round(f["contribution"], 3)) for f in verdict["fired_rules"]],
        "facts": [(f["id"], f["actor"], f["type"], f["value"], f["confidence"]) for f in verdict["facts"]],
        "expect": meta["expect"], "warnings": recon["warnings"], "confidence": recon["confidence"],
    })
    del store
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--noise", type=float, default=1.5)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--keep", default=None, help="keep case data in this directory instead of a temp dir")
    a = ap.parse_args()
    names = a.names or sorted(p.name for p in (ROOT / "samples").iterdir() if (p / "dashcam.mp4").is_file())
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = a.keep or tmp_dir
        os.environ["CRASHLENS_DATA_DIR"] = tmp
        from crashlens import store

        store.DATA_DIR = Path(tmp)
        for name in names:
            res = evaluate(name, a.noise, a.seed)
            (ROOT / "samples" / name / "eval.json").write_text(json.dumps(res, indent=1, default=str))
            print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
