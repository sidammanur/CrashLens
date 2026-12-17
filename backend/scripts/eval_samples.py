"""Score the real pipeline against ground truth on the Blender-rendered dashcam samples.

For each samples/<name>/ (dashcam.mp4 + truth.json) this drives the actual API in-process (upload -> ingest ->
confirm impact -> frames -> YOLO detection -> calibration -> reconstruction -> facts -> verdict), with the four
calibration clicks computed from the known render camera (plus optional pixel noise, like a real user's clicks).
It then compares speeds, the other vehicle's relative position, the impact time and the verdict with the truth.

Run:  backend/.venv/bin/python backend/scripts/eval_samples.py [name ...] [--noise 1.5] [--seed 1]
Writes a provenance-stamped results/eval_synthetic_<tag>_<sha>.{json,md} and prints a summary table.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from crashlens.evaluation import metrics, provenance  # noqa: E402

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


BOX_CENTRE_Z = 0.75  # m: the middle of a car's height, where a user taps its box


def tap_other(truth: dict, clip_start_s: float, fps: float, frame: int) -> tuple[float, float]:
    """A user's tap on the other vehicle (B): its box centre on clip frame `frame`, through the render camera."""
    t = clip_start_s + frame / fps
    a, b = interp_pose(truth["vehicles"][0]["track"], t), interp_pose(truth["vehicles"][1]["track"], t)
    cam = np.array([a["x"] + MOUNT[0] * math.cos(a["heading"]), a["y"] + MOUNT[0] * math.sin(a["heading"]), MOUNT[2]])
    u, v = project(np.array([b["x"], b["y"], BOX_CENTRE_Z]), cam, a["heading"])
    return float(u), float(v)


TAP_MARGIN_PX = 20  # a tap this far inside the picture's edge


def visible_tap_frame(truth: dict, clip_start_s: float, fps: float, impact_frame: int) -> int | None:
    """The latest frame before the impact (from 0.3 s before it back to the clip start) on which B's box centre is in
    front of the camera and inside the picture: where a user would tap it when the app names no frame."""
    for k in range(impact_frame - max(1, round(0.3 * fps)), -1, -1):
        t = clip_start_s + k / fps
        a, b = interp_pose(truth["vehicles"][0]["track"], t), interp_pose(truth["vehicles"][1]["track"], t)
        ahead = (b["x"] - a["x"]) * math.cos(a["heading"]) + (b["y"] - a["y"]) * math.sin(a["heading"]) > MOUNT[0] + 1
        u, v = tap_other(truth, clip_start_s, fps, k)
        if ahead and TAP_MARGIN_PX <= u <= WIDTH - TAP_MARGIN_PX and TAP_MARGIN_PX <= v <= HEIGHT - TAP_MARGIN_PX:
            return k
    return None


def interp_pose(track: list[dict], t: float) -> dict:
    ts = np.array([p["t"] for p in track])
    return {k: float(np.interp(t, ts, [p[k] for p in track])) for k in ("x", "y", "heading", "speed")}


def dash_ahead_m(truth: dict, t: float) -> float:
    """How far ahead of the camera the nearest dash start the simulated user would click lies (at least 3 m out)."""
    a = interp_pose(truth["vehicles"][0]["track"], t)
    cam_y = a["y"] + MOUNT[0] * math.sin(a["heading"])
    y0 = -EXTENT + DASH_CYCLE * math.ceil((cam_y + 3.0 + EXTENT) / DASH_CYCLE)
    return y0 - cam_y


def calibration_frame(truth: dict, clip_start_s: float, fps: float) -> int:
    """The frame the simulated user calibrates on: the first frame if a dash start is within 3-10 m (the calibration
    screen asks for lines as close to you as the road is visible), else the first frame in the next second that has
    one. Frame 0 for the three original samples, so their clicks are unchanged."""
    for k in range(int(fps) + 1):
        if dash_ahead_m(truth, clip_start_s + k / fps) <= 10.0:
            return k
    return 0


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


KEY = {
    "speed_over_limit": "speed_mph",
    "signal_state_at_entry": "signal_state",
    "oncoming_ttc_s": "ttc_s",
    "following_time_gap": "gap_s",
    "could_avoid": "could_avoid",
    "impact": "impact_type",
    "turning_left": None,
    "braking_onset": "t_before_impact_s",
    "lane_change": "gap_s",
    "stopped_at_stop_sign": "stopped",
}


def fact_check(truth: dict, facts: list[dict], clip_start: float) -> dict:
    """The same fact extractor run on the ground-truth tracks (cut to the analysed window), compared fact by fact."""
    from crashlens.pipeline import facts as facts_stage
    from crashlens.schemas import CaseMeta

    t0 = clip_start
    scene = {k: v for k, v in truth.items() if k != "meta"}
    scene = json.loads(json.dumps(scene))
    for v in scene["vehicles"]:
        v["track"] = [{**p, "t": round(p["t"] - t0, 4)} for p in v["track"] if t0 - 1e-6 <= p["t"] <= t0 + 7.0]
    scene["impact"]["t"] = round(scene["impact"]["t"] - t0, 3)
    scene["duration_s"] = 7.0
    for s in scene["signals"]:
        s["states"] = [{"t": max(0.0, p["t"] - t0), "s": p["s"]} for p in s["states"]]
    meta = CaseMeta(
        case_id="truth",
        evidence_sha256="0" * 64,
        received_at="2026-11-21T00:00:00Z",
        location_type=truth["meta"]["location_type"],
        posted_limit_mph=truth["meta"]["posted_limit_mph"],
    )
    tf = facts_stage.extract(scene, meta, {"confidence": 0.9, "signals_inferred": ["SB"]})
    truth_map = {(f.type, f.actor): f.value for f in tf if f.type in KEY}
    rec_map = {(f["type"], f["actor"]): f["value"] for f in facts if f["type"] in KEY}
    rows, missing, spurious = [], [], []
    for k, tv in truth_map.items():
        field = KEY[k[0]]
        if k not in rec_map:
            missing.append(f"{k[0]}:{k[1]}")
            continue
        rv = rec_map[k]
        rows.append(
            {
                "fact": f"{k[0]}:{k[1]}",
                "truth": tv.get(field) if field else True,
                "recon": rv.get(field) if field else True,
            }
        )
    spurious = [f"{k[0]}:{k[1]}" for k in rec_map if k not in truth_map]
    return {"compared": rows, "missing": missing, "spurious": spurious}


STATUTE_RULE = {
    "545.152": "left_turn_yield",
    "544.007": "red_light",
    "545.062": "follow_too_close",
    "545.153": "stop_sign",
    "545.060": "unsafe_lane_change",
    "545.051": "left_of_center",
}


def _verdict_correct(expect: str, verdict: dict) -> bool | None:
    """expect looks like "B (ran a red light, § 544.007)": that driver carries the larger share and that statute's
    rule fired against them."""
    split, fired = verdict.get("split"), {(f["rule_id"], f["charges"]) for f in verdict.get("fired_rules", [])}
    if not split:
        return False
    d = expect.strip()[0]
    rule = next((r for st, r in STATUTE_RULE.items() if st in expect), None)
    return split[d] > 0.5 and (rule is None or (rule, d) in fired)


def verdict_outcome(expect: str, verdict: dict) -> str:
    """correct | abstained (no split: insufficient evidence) | wrong_driver (the driver who isn't at fault carries
    half or more) | right_driver_wrong_rule. Abstaining is acceptable; wrong_driver must stay at 0."""
    split = verdict.get("split")
    if not split:
        return "abstained"
    if _verdict_correct(expect, verdict):
        return "correct"
    d = expect.strip()[0]
    other = "B" if d == "A" else "A"
    return "wrong_driver" if split[other] >= 0.5 else "right_driver_wrong_rule"


def outcome_counts(rows: list[dict]) -> dict:
    keys = ("correct", "abstained", "wrong_driver", "right_driver_wrong_rule", "no_result")
    c = {k: sum(1 for r in rows if (r.get("outcome") or "no_result") == k) for k in keys}
    c["wrong_driver_rate"] = round(c["wrong_driver"] / len(rows), 3) if rows else None
    return c


BUCKETS = ((0, 10), (10, 20), (20, 40), (40, 60))


def write_synthetic_results(results: list[dict], header: dict, tag: str) -> Path:
    rows = []
    for r in results:
        a = r.get("a_speed") or {"n": 0, "mae_mph": None, "median_pct": None, "max_abs_mph": None}
        ok = r.get("ego_frames_ok", "")
        rows.append(
            {
                "clip": r["sample"],
                "conditions": {"light": "day", "surface": "dry", "road": r.get("location_type")},
                **a,
                "verdict_correct": r.get("verdict_correct"),
                "outcome": r.get("outcome"),
                "split": r.get("split"),
                "reason": f"stage {r['status']['stage']}"
                if r["status"]["stage"] != "done"
                else f"ego frames measured {ok}",
            }
        )
    pairs = [p for r in results for p in r.get("b_pos_err_by_distance", [])]
    by_dist = {}
    for lo, hi in BUCKETS:
        e = [err for d, err in pairs if lo <= d < hi]
        by_dist[f"{lo}-{hi} m"] = {
            "n": len(e),
            "median_m": round(float(np.median(e)), 2) if e else None,
            "p90_m": round(float(np.percentile(e, 90)), 2) if e else None,
        }
    summary = metrics.summarize(rows)
    payload = {
        **header,
        "kind": "synthetic rendered samples (exact ground truth)",
        "rows": rows,
        "summary": summary,
        "b_position_error_by_distance": by_dist,
        "verdicts_correct": f"{sum(1 for r in rows if r['verdict_correct'])}/{len(rows)}",
        "outcomes": outcome_counts(rows),
    }
    md = metrics.markdown_table("Synthetic samples: own-speed error", header, rows, summary)
    oc = payload["outcomes"]
    md += (
        f"\n## Verdicts\n\n**Wrong driver: {oc['wrong_driver']}/{len(rows)}** (must be 0) · correct {oc['correct']} · "
        f"abstained {oc['abstained']} · right driver, wrong rule {oc['right_driver_wrong_rule']}\n\n"
        "| Clip | Outcome | Split |\n|---|---|---|\n"
        + "".join(f"| {r['clip']} | {r['outcome']} | {r['split']} |\n" for r in rows)
    )
    md += (
        "\n## Other-vehicle position error vs distance\n\n| Distance | Samples | Median (m) | p90 (m) "
        "|\n|---|---|---|---|\n"
        + "".join(f"| {k} | {v['n']} | {v['median_m']} | {v['p90_m']} |\n" for k, v in by_dist.items())
    )
    ft = provenance.flags_tag(header["perf_flags"])
    path = provenance.write_results(f"eval_synthetic_{tag}" + (f"_{ft}" if ft else ""), payload, md)
    if pairs:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        d, e = np.array(pairs).T
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.scatter(d, e, s=8, alpha=0.5, label="per frame")
        mids = [(lo + hi) / 2 for lo, hi in BUCKETS if by_dist[f"{lo}-{hi} m"]["n"]]
        meds = [by_dist[f"{lo}-{hi} m"]["median_m"] for lo, hi in BUCKETS if by_dist[f"{lo}-{hi} m"]["n"]]
        ax.plot(mids, meds, "o-", color="black", label="bucket median")
        ax.set_xlabel("true distance to the other vehicle (m)")
        ax.set_ylabel("position error (m)")
        ax.set_title(f"Position error vs distance (synthetic, {header['git_sha']})")
        ax.legend()
        fig.tight_layout()
        fig.savefig(path.with_name(path.stem + "_distance.png"), dpi=130)
        plt.close(fig)
    return path


def evaluate(name: str, noise: float, seed: int) -> dict:
    from fastapi.testclient import TestClient

    from crashlens import store
    from crashlens.api import app

    sample = ROOT / "samples" / name
    truth = json.loads((sample / "truth.json").read_text())
    meta = truth["meta"]
    client = TestClient(app)
    with open(sample / "dashcam.mp4", "rb") as fh:
        r = client.post(
            "/cases",
            files={"video": ("dashcam.mp4", fh, "video/mp4")},
            data={
                "location_type": meta["location_type"],
                "posted_limit_mph": str(meta["posted_limit_mph"]),
                "user_vehicle": "A",
                "description": meta["title"],
            },
        )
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
    k_cal = calibration_frame(truth, frames["clip_start_s"], frames["fps"])
    pts, w, length = clicks(truth, frames["clip_start_s"] + k_cal / frames["fps"], rng, noise)
    body = {
        "frame": k_cal,
        "points": pts,
        "width_m": w,
        "length_m": length,
        "other": None,
        "left_line": meta.get("left_line", "unknown"),
    }
    r = client.post(f"/cases/{case}/calibration", json=body)
    tapped: dict | None = None  # the app asked which car is B and the harness tapped it from the ground truth

    def tap(frame: int, why: str) -> None:
        nonlocal tapped
        u, v = tap_other(truth, frames["clip_start_s"], frames["fps"], frame)
        body["other"] = {"frame": int(frame), "u": round(u, 1), "v": round(v, 1)}
        tapped = {"why": why, **body["other"]}

    if r.status_code == 422 and "Tap the other vehicle" in r.text:
        # the frame a user would tap on: 1 s before the impact the app marked (B is in view and not yet hit)
        k_tap = visible_tap_frame(
            truth, frames["clip_start_s"], frames["fps"], int(round(frames["impact_t_clip"] * frames["fps"]))
        )
        if k_tap is not None:
            tap(k_tap, r.json()["detail"])
            r = client.post(f"/cases/{case}/calibration", json=body)
    if r.status_code == 422:
        return {"sample": name, "expect": meta["expect"], "outcome": None,
                "status": {"stage": "failed", "message": f"calibration refused: {r.text[:300]}"}}  # fmt: skip
    r.raise_for_status()
    st = client.get(f"/cases/{case}/status").json()
    m = re.search(r"Tap the other vehicle on frame (\d+)", st.get("message") or "")
    if st["stage"] != "done" and m:  # a possible track switch: tap B on the frame the app names
        tap(int(m.group(1)), st["message"])
        r = client.post(f"/cases/{case}/calibration", json=body)
        r.raise_for_status()
        st = client.get(f"/cases/{case}/status").json()
    out: dict = {
        "tapped": tapped,
        "sample": name,
        "location_type": meta["location_type"],
        "case_id": case,
        "auto_impact_t": auto_t,
        "truth_impact_t": truth["impact"]["t"],
        "status": st,
        "vehicle_tracks": len(dets["tracks"]),
        "click_noise_px": noise,
    }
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
    a_est, a_tru, dist_err = [], [], []
    for p in ra:
        t = p["t"]
        if t > t_imp_true - 0.3:
            break
        q = interp_pose(ta, t + off)
        sa.append(abs(p["speed"] - q["speed"]))
        a_est.append(p["speed"])
        a_tru.append(q["speed"])
        rp = interp_pose(rb, t)
        qb = interp_pose(tb, t + off)
        # relative position of B in A's frame, reconstruction vs truth (alignment-invariant)
        rr = rel_frame(p["x"], p["y"], p["heading"], rp["x"], rp["y"])
        tr = rel_frame(q["x"], q["y"], q["heading"], qb["x"], qb["y"])
        dist = math.hypot(*tr)
        if dist < 60:  # only where B is reasonably in view
            pos.append(math.hypot(rr[0] - tr[0], rr[1] - tr[1]))
            dist_err.append((round(dist, 2), round(pos[-1], 3)))
            sb.append(abs(rp["speed"] - qb["speed"]))
    a_true = float(np.mean([interp_pose(ta, p["t"] + off)["speed"] for p in ra if p["t"] < t_imp_true - 0.3]))
    out.update(
        {
            "camera_height_m": recon["camera_height_m"],
            "focal_px": recon["focal_px"],
            "focal_source": recon["focal_source"],
            "true_focal_px": round((WIDTH / 2) / math.tan(math.radians(HFOV_DEG) / 2), 1),
            "ego_frames_ok": f"{recon['ego_frames_ok']}/{recon['ego_frames_total']}",
            "a_speed_mae_ms": round(float(np.mean(sa)), 2),
            "a_speed_err_pct": round(100 * float(np.mean(sa)) / a_true, 1),
            "b_speed_mae_ms": round(float(np.mean(sb)), 2) if sb else None,
            "b_rel_pos_err_m": {
                "median": round(float(np.median(pos)), 2),
                "p90": round(float(np.percentile(pos, 90)), 2),
            }
            if pos
            else None,
            "impact_t_err_s": round(scene["impact"]["t"] - t_imp_true, 2),
            "impact_type": scene["impact"]["type"],
            "truth_impact_type": truth["impact"]["type"],
            "split": verdict["split"],
            "fired": [(f["rule_id"], f["charges"], round(f["contribution"], 3)) for f in verdict["fired_rules"]],
            "facts": [(f["id"], f["actor"], f["type"], f["value"], f["confidence"]) for f in verdict["facts"]],
            "expect": meta["expect"],
            "warnings": recon["warnings"],
            "confidence": recon["confidence"],
            "fact_check": fact_check(truth, verdict["facts"], frames["clip_start_s"]),
            "a_speed": metrics.speed_errors(a_est, a_tru),
            "b_pos_err_by_distance": dist_err,
            "verdict_correct": _verdict_correct(meta["expect"], verdict),
            "outcome": verdict_outcome(meta["expect"], verdict),
        }
    )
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
        header = provenance.header(" ".join(["python", "scripts/eval_samples.py", *sys.argv[1:]]))
        results = []
        for name in names:
            res = evaluate(name, a.noise, a.seed)
            results.append(res)
            print(
                json.dumps(
                    {k: res.get(k) for k in ("sample", "a_speed", "split", "outcome", "impact_t_err_s")}, default=str
                )
            )
        path = write_synthetic_results(results, header, f"noise{a.noise:g}_seed{a.seed}")
        oc = json.loads(path.read_text())["outcomes"]
        print(f"wrote {path}")
        print(
            f"VERDICTS: wrong driver {oc['wrong_driver']}/{len(results)} (must be 0) · correct {oc['correct']} · "
            f"abstained {oc['abstained']} · right driver, wrong rule {oc['right_driver_wrong_rule']}"
        )


if __name__ == "__main__":
    main()
