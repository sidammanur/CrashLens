"""Landing-page media from CrashLens's own synthetic sample runs (no real footage, no stock imagery).

For each sample case it writes, into frontend/public/landing/samples/:
  <slug>.mp4   the sample's dashcam clip, re-encoded small for the web (960 px wide, no audio)
  <slug>.json  per analysed frame: the other vehicle's box in the frame (0-1 coordinates), each vehicle's speed where it
               was measured (or carried across a gap of 0.3 s or less) and the light facing the camera car. Assumed or
               physically implausible samples give no number: the chips then show "-", never a guess.

Usage (after running the samples, e.g. scripts/eval_samples.py, into a data folder):
  CRASHLENS_DATA_DIR=<data> .venv/bin/python scripts/landing_media.py left-turn=<case_id> red-light=<case_id> ...
It refuses to overwrite an existing output file.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

from crashlens import store

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "public" / "landing" / "samples"
SAMPLES = ROOT / "samples"
MPH = 2.236936
USABLE = {"measured", "interpolated"}


def speed_at(track: list[dict], t: float) -> float | None:
    """The speed of the nearest sample within 0.06 s of t, if it was measured or carried across a short gap."""
    best = min(track, key=lambda p: abs(p["t"] - t), default=None)
    if best is None or abs(best["t"] - t) > 0.06 or best.get("kind", "measured") not in USABLE:
        return None
    return round(best["speed"] * MPH, 1)


def state_at(states: list[dict], t: float) -> str:
    s = "unknown"
    for x in states:
        if x["t"] <= t + 1e-9:
            s = x["s"]
    return s


def export(slug: str, case_id: str) -> None:
    d = store.case_dir(case_id)
    det = json.loads((d / "detections.json").read_text())
    scene = json.loads((d / "scene.json").read_text())
    recon = json.loads((d / "recon.json").read_text())
    other = recon["other_track"]
    w, h = det["width"], det["height"]
    tracks = {v["id"]: v["track"] for v in scene["vehicles"]}
    sig = next((s for s in scene["signals"] if s["faces"] == "A"), None)
    frames = []
    for f in det["frames"]:
        box = next((o["bbox"] for o in f["objects"] if o.get("track") == other), None)
        frames.append({
            "t": round(f["t"], 2),
            "b": [round(box[0] / w, 4), round(box[1] / h, 4), round(box[2] / w, 4), round(box[3] / h, 4)]
            if box else None,
            "bMph": speed_at(tracks.get("B", []), f["t"]),
            "aMph": speed_at(tracks.get("A", []), f["t"]),
            "signal": state_at(sig["states"], f["t"]) if sig else None,
        })
    data = {"case_id": case_id, "fps": det["fps"], "impact_t": round(scene["impact"]["t"], 2), "frames": frames}
    OUT.mkdir(parents=True, exist_ok=True)
    js, mp4 = OUT / f"{slug}.json", OUT / f"{slug}.mp4"
    for p in (js, mp4):
        if p.exists():
            sys.exit(f"refusing to overwrite {p}")
    js.write_text(json.dumps(data, separators=(",", ":")))
    src = SAMPLES / slug / "dashcam.mp4"
    if not src.exists():
        src = SAMPLES / "expanded" / slug / "dashcam.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", str(src), "-vf", "scale=960:-2",
                    "-c:v", "libx264", "-crf", "30", "-preset", "slow", "-pix_fmt", "yuv420p", "-an",
                    "-movflags", "+faststart", str(mp4)], check=True)
    print(f"{slug}: {len(frames)} frames, {js.stat().st_size // 1024} KB json, {mp4.stat().st_size // 1024} KB video")


def export_trace(slug: str, case_id: str) -> None:
    """<slug>.trace2.json: the road layout and both vehicles' paths (time, position in metres, how each sample was
    known) and the impact, for the landing's top-down trace. One sample per 0.1 s, up to 0.3 s after the impact."""
    scene = json.loads((store.case_dir(case_id) / "scene.json").read_text())
    vehicles = []
    for v in scene["vehicles"]:
        kept, last = [], -1.0
        for p in v["track"]:
            if p["t"] - last >= 0.1 - 1e-9 and p["t"] <= scene["impact"]["t"] + 0.3:
                kept.append({"t": round(p["t"], 2), "x": round(p["x"], 2), "y": round(p["y"], 2),
                             "kind": p.get("kind", "measured")})
                last = p["t"]
        vehicles.append({"id": v["id"], "track": kept})
    out = OUT / f"{slug}.trace2.json"  # v2 adds the road; .trace.json (v1, no road) is kept
    if out.exists():
        sys.exit(f"refusing to overwrite {out}")
    imp = scene["impact"]
    road = {k: scene["road"][k] for k in ("template", "lanes_per_dir", "lane_width_m")}
    out.write_text(json.dumps({"case_id": case_id, "impact": {"t": imp["t"], "pos": imp["pos"]}, "road": road,
                               "vehicles": vehicles}, separators=(",", ":")))
    print(f"{slug}: trace {out.stat().st_size // 1024} KB")


def _dispute_once(fixture: str, fact_id: str, new_value: str, evidence: str) -> tuple[dict, dict, dict]:
    """Dispute one fact of a copy of a bundled sample in a temporary data folder, through the real API."""
    import os
    import shutil
    import tempfile

    from fastapi.testclient import TestClient

    from crashlens.api import app

    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CRASHLENS_DATA_DIR"] = tmp
        store.DATA_DIR = Path(tmp)
        case = Path(tmp) / "cases" / fixture
        shutil.copytree(store.FIXTURES_DIR / fixture, case)
        meta = json.loads((case / "case.json").read_text())
        (case / "case.json").write_text(json.dumps({**meta, "sample": False}))
        c = TestClient(app)
        before = c.get(f"/cases/{fixture}/verdict").json()
        fact = next(f for f in before["facts"] if f["id"] == fact_id)
        key = next(iter(fact["value"]))
        body = {"fact_id": fact_id, "new_value": {**fact["value"], key: new_value}, "evidence_type": evidence}
        r = c.post(f"/cases/{fixture}/disputes", json=body)
        r.raise_for_status()
        return fact, before, r.json()


def export_disputes(slug: str, fixture: str, fact_id: str, new_value: str) -> None:
    """<slug>.disputes.json: a recorded "what if" for the landing's dispute demo, in two steps on fresh copies of the
    bundled sample: the user's word alone (weakest evidence), then a second video. Each records the engine's outcome
    (flipped or contested) and the verdict before and after. The bundled fixture itself is never changed."""

    def keep(v: dict) -> dict:
        return {"status": v["status"], "split": v["split"], "split_range": v["split_range"],
                "confidence_level": v.get("confidence_level"), "confidence_reasons": v.get("confidence_reasons") or [],
                "fired": [{"title": x["title"], "charges": x["charges"], "statute": x["statute"]}
                          for x in v["fired_rules"]]}

    steps = []
    for evidence in ("user_word", "second_video"):
        fact, before, res = _dispute_once(fixture, fact_id, new_value, evidence)
        steps.append({"evidence": evidence, "outcome": res["dispute"]["outcome"], "before": keep(before),
                      "after": keep(res["verdict"])})
    key = next(iter(fact["value"]))
    out = OUT / f"{slug}.disputes.json"
    if out.exists():
        sys.exit(f"refusing to overwrite {out}")
    out.write_text(json.dumps({"case_id": fixture, "fact": {"id": fact_id, "type": fact["type"], "actor": fact["actor"],
                                                             "old": fact["value"][key], "new": new_value},
                               "steps": steps}, indent=1))
    for st in steps:
        print(f"{slug}: {st['evidence']}: {st['outcome']}; split {st['before']['split']} -> {st['after']['split']}")


if __name__ == "__main__":
    if "--disputes" in sys.argv:  # --disputes <slug> <fixture> <fact_id> <new value>
        export_disputes(*sys.argv[sys.argv.index("--disputes") + 1:][:4])
        sys.exit(0)
    trace = "--trace" in sys.argv
    for arg in (a for a in sys.argv[1:] if a != "--trace"):
        slug, case_id = arg.split("=", 1)
        (export_trace if trace else export)(slug, case_id)
