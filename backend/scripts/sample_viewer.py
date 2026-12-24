"""Data for the sample viewer (landing hero and ?page=samples), from CrashLens's own runs on the synthetic samples.

For each synthetic sample (a reconstruction kept by `eval_samples.py --keep <dir>`), it writes:

  frontend/public/samples/<slug>/
    footage.mp4    the Blender-rendered dashcam clip, re-encoded small for the web (960 px wide, no audio)
    poster.jpg     a still from the footage, shown while a mode loads
    scene.json     the reconstruction (what the 3D replay draws)
    verdict.json   the verdict, as the API returns it
    readings.json  per analysed frame: B's box in the frame (0-1) and each vehicle's measured speed (mph), or null
    truth.json     the true path of B from samples/<slug>/truth.json placed around the reconstruction, and the error
  frontend/public/samples/index.json   the list, with a one-line caption per sample
  backend/fixtures/sample-<slug>/      the same case as a bundled results-only sample ("Open the full case")

Usage:
  .venv/bin/python scripts/sample_viewer.py --from <kept data dir> --noise 1.5 --seed 1 left-turn=<case> ...
It refuses to overwrite anything that exists.

Truth placement: the reconstruction has its own coordinate frame, so the true path is placed by A. For every
reconstructed A sample, the true B is put at its true offset from the true A (right, forward), measured from the
reconstructed A. The error chip is B's relative position error, the eval's own measure (scripts/eval_samples.py), at
the last scored moment (0.3 s before the impact: contact frames aren't scored).

The leak check (find_local_clip_leaks) is used by the tests and the build: the real clips in
backend/data/local-samples/ are third-party footage and must never be in git or in a build, by name or by content,
and nothing named after a configured local sample (frames, posters) may ship either: only derived .json data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import numpy as np  # noqa: E402

PUBLIC = ROOT / "frontend" / "public" / "samples"
FIXTURES = ROOT / "backend" / "fixtures"
SAMPLES = ROOT / "samples"
LOCAL_SAMPLES = Path("backend") / "data" / "local-samples"
LOCAL_NAMES = {"carcrash1.mp4", "dashcam-rear-end.mp4"}  # the real clips we have no rights to distribute
VIDEO = (".mp4", ".mov", ".m4v", ".webm")
BUILD_DIRS = [Path("frontend") / "dist", Path("dist"), Path("site"), Path("frontend") / "public"]
MPH = 2.236936
SCORED = {"measured", "interpolated"}
SKIP_BEFORE_IMPACT_S = 0.3
TITLES = {
    "lane-change": "Unsafe lane change",
    "left-turn": "Left turn across oncoming traffic",
    "red-light": "Cross traffic runs a red light",
    "rear-end": "Following too closely",
}


# ------------------------------------------------------------------ truth placed around the reconstruction
def _interp(track: list[dict], t: float) -> dict:
    ts = np.array([p["t"] for p in track])
    return {k: float(np.interp(t, ts, [p[k] for p in track])) for k in ("x", "y", "heading")}


def _rel(ax: float, ay: float, ah: float, bx: float, by: float) -> tuple[float, float]:
    """B's offset from A in A's frame: (right, forward). Same as eval_samples.rel_frame."""
    dx, dy = bx - ax, by - ay
    return dx * math.sin(ah) - dy * math.cos(ah), dx * math.cos(ah) + dy * math.sin(ah)


def _place(ax: float, ay: float, ah: float, right: float, fwd: float) -> tuple[float, float]:
    """The point at (right, forward) from a pose: the inverse of _rel."""
    return ax + right * math.sin(ah) + fwd * math.cos(ah), ay - right * math.cos(ah) + fwd * math.sin(ah)


def truth_overlay(scene: dict, truth: dict) -> dict:
    """{"paths": {"B": [[t, x, y], ...]}, "error": {"b_rel_m", "t"} or None}. The path is in the reconstruction's
    frame, one point per reconstructed A sample; the error is scored on measured (or briefly interpolated) B samples."""
    off = scene.get("clip_offset_s", 0.0)
    ra = next(v for v in scene["vehicles"] if v["id"] == "A")["track"]
    rb = next(v for v in scene["vehicles"] if v["id"] == "B")["track"]
    ta, tb = truth["vehicles"][0]["track"], truth["vehicles"][1]["track"]
    t_end = truth["impact"]["t"] - off
    rb_t = np.array([p["t"] for p in rb])
    ghost_b, err = [], None
    for p in ra:
        t = p["t"]
        if t > t_end + 0.3:
            break
        qa, qb = _interp(ta, t + off), _interp(tb, t + off)
        right, fwd = _rel(qa["x"], qa["y"], qa["heading"], qb["x"], qb["y"])
        gx, gy = _place(p["x"], p["y"], p["heading"], right, fwd)
        ghost_b.append([round(t, 3), round(gx, 3), round(gy, 3)])
        if t > t_end - SKIP_BEFORE_IMPACT_S + 1e-9 or not len(rb):
            continue
        k = int(np.argmin(np.abs(rb_t - t)))
        if abs(rb_t[k] - t) > 0.06 or rb[k].get("kind", "measured") not in SCORED:
            continue
        rr = _rel(p["x"], p["y"], p["heading"], rb[k]["x"], rb[k]["y"])
        err = {"b_rel_m": round(math.hypot(rr[0] - right, rr[1] - fwd), 3), "t": round(t, 3)}
    return {"paths": {"B": ghost_b}, "error": err}


# ------------------------------------------------------------------ the one-line caption (shared with the API)
from crashlens.samples import abstain_note, caption  # noqa: E402
from crashlens.samples import source as sample_source  # noqa: E402


# ------------------------------------------------------------------ readings for the chips and the box overlay
def _speed_at(track: list[dict], t: float) -> float | None:
    best = min(track, key=lambda p: abs(p["t"] - t), default=None)
    if best is None or abs(best["t"] - t) > 0.06 or best.get("kind", "measured") not in SCORED:
        return None
    return round(best["speed"] * MPH, 1)


def readings(case: Path) -> dict:
    det = json.loads((case / "detections.json").read_text())
    scene = json.loads((case / "scene.json").read_text())
    other = json.loads((case / "recon.json").read_text())["other_track"]
    w, h = det["width"], det["height"]
    tracks = {v["id"]: v["track"] for v in scene["vehicles"]}
    frames = []
    for f in det["frames"]:
        box = next((o["bbox"] for o in f["objects"] if o.get("track") == other), None)
        frames.append({
            "t": round(f["t"], 2),
            "b": [round(box[0] / w, 4), round(box[1] / h, 4), round(box[2] / w, 4), round(box[3] / h, 4)]
            if box else None,
            "aMph": _speed_at(tracks.get("A", []), f["t"]),
            "bMph": _speed_at(tracks.get("B", []), f["t"]),
        })
    return {"fps": det["fps"], "frames": frames}


# ------------------------------------------------------------------ the leak check
def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_local_clip_leaks(root: Path) -> list[str]:
    """Every place a local-only real clip turns up: tracked in git (by name, by folder or by content), or in a build
    or public folder (by name or by content, so a renamed copy is caught). Empty when clean."""
    local = root / LOCAL_SAMPLES
    clips = [p for p in local.glob("*") if p.is_file() and p.suffix.lower() in VIDEO] if local.is_dir() else []
    hashes = {_sha(p): p.name for p in clips}
    problems = []
    tracked = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True).stdout.split("\n")
    for rel in filter(None, tracked):
        p = root / rel
        if p.name in LOCAL_NAMES or rel.startswith(LOCAL_SAMPLES.as_posix() + "/"):
            problems.append(f"tracked in git: {rel}")
        elif p.suffix.lower() in VIDEO and p.is_file() and _sha(p) in hashes:
            problems.append(f"tracked in git: {rel} (same bytes as {hashes[_sha(p)]})")
    # anything named after a configured local sample (frames, posters, thumbnails) other than derived JSON data
    cfg = local / "samples.json"
    slugs = [e["slug"] for e in json.loads(cfg.read_text()).get("samples", [])] if cfg.is_file() else []
    for rel in filter(None, tracked):
        if any(s in rel for s in slugs) and not rel.endswith(".json"):
            problems.append(f"tracked in git: {rel} (named after a local-only sample)")
    for b in BUILD_DIRS:
        for p in (root / b).rglob("*") if (root / b).is_dir() else []:
            rel = str(p.relative_to(root))
            if p.is_file() and any(s in rel for s in slugs) and p.suffix.lower() != ".json":
                problems.append(f"in a build: {rel} (named after a local-only sample; only derived .json may ship)")
    for b in BUILD_DIRS:
        if not (root / b).is_dir():
            continue
        for p in (root / b).rglob("*"):
            if not p.is_file() or p.suffix.lower() not in VIDEO:
                continue
            if p.name in LOCAL_NAMES:
                problems.append(f"in a build: {p.relative_to(root)}")
            elif _sha(p) in hashes:
                problems.append(f"in a build: {p.relative_to(root)} (same bytes as {hashes[_sha(p)]})")
    return problems


# ------------------------------------------------------------------ export
def _encode(src: Path, mp4: Path, poster: Path, poster_t: float) -> None:
    import imageio_ffmpeg

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, "-loglevel", "error", "-i", str(src), "-vf", "scale=960:-2", "-c:v", "libx264", "-crf", "30",
                    "-preset", "slow", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(mp4)], check=True)
    _poster(src, poster, poster_t)


def _poster(src: Path, poster: Path, poster_t: float) -> None:
    """One still of the source video at video time poster_t."""
    import imageio_ffmpeg

    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-ss", f"{poster_t:.2f}", "-i", str(src),
                    "-frames:v", "1", "-vf", "scale=960:-2", "-q:v", "5", "-y", str(poster)], check=True)


def poster_time(scene: dict) -> float:
    """1.5 s before the impact, in video time: scene time + clip_offset_s."""
    return max(0.0, scene["impact"]["t"] - 1.5 + float(scene.get("clip_offset_s") or 0.0))


def export(slug: str, case_id: str, data: Path, noise: float, seed: int) -> dict:
    import os

    os.environ["CRASHLENS_DATA_DIR"] = str(data)
    from fastapi.testclient import TestClient

    from crashlens import store
    from crashlens.api import app

    store.DATA_DIR = data
    case = data / "cases" / case_id
    out, fixture = PUBLIC / slug, FIXTURES / f"sample-{slug}"
    for p in (out, fixture):
        if p.exists():
            sys.exit(f"refusing to overwrite {p}")
    scene = json.loads((case / "scene.json").read_text())
    truth = json.loads((SAMPLES / sample_source(slug) / "truth.json").read_text())
    r = TestClient(app).get(f"/cases/{case_id}/verdict")
    r.raise_for_status()
    verdict = r.json()
    overlay = truth_overlay(scene, truth)
    out.mkdir(parents=True)
    (out / "scene.json").write_text(json.dumps(scene, separators=(",", ":")))
    (out / "verdict.json").write_text(json.dumps(verdict, separators=(",", ":")))
    (out / "readings.json").write_text(json.dumps(readings(case), separators=(",", ":")))
    (out / "truth.json").write_text(json.dumps(overlay, separators=(",", ":")))
    _encode(SAMPLES / sample_source(slug) / "dashcam.mp4", out / "footage.mp4", out / "poster.jpg", poster_time(scene))

    fid = f"sample-{slug}"  # the same reconstruction as a bundled results-only sample case
    fixture.mkdir(parents=True)
    meta = json.loads((case / "case.json").read_text())
    meta.update(case_id=fid, sample=True,
                description=f"Synthetic sample: {TITLES.get(slug, slug)} (reconstructed from the rendered video, "
                            f"simulated calibration clicks ±{noise:g} px)")
    (fixture / "case.json").write_text(json.dumps(meta, indent=1))
    (fixture / "scene.json").write_text(json.dumps({**scene, "case_id": fid}, indent=1))
    shutil.copy(case / "facts.json", fixture / "facts.json")
    item = {"slug": slug, "kind": "synthetic", "title": TITLES.get(slug, slug), "caption": caption(verdict),
            **({"abstain_note": note} if (note := abstain_note(verdict)) else {}),
            "case_id": fid, "impact_t": scene["impact"]["t"], "duration_s": scene["duration_s"],
            "error": overlay["error"], "run": {"click_noise_px": noise, "seed": seed}}
    print(f"{slug}: {item['caption']} · error {item['error']}")
    return item


def refresh_notes() -> None:
    """Each index entry's abstention note, from that sample's committed verdict (make check-samples confirms the
    verdict matches a fresh run)."""
    index = PUBLIC / "index.json"
    data = json.loads(index.read_text())
    for it in data["samples"]:
        note = abstain_note(json.loads((PUBLIC / it["slug"] / "verdict.json").read_text()))
        it.pop("abstain_note", None)
        if note:
            it["abstain_note"] = note
    index.write_text(json.dumps(data, indent=1))


def set_aside(slug: str, backup: Path) -> None:
    """Before re-exporting a sample: move its public files and fixture into `backup` (never deleted) and drop its
    index entry."""
    backup.mkdir(parents=True, exist_ok=True)
    for src in (PUBLIC / slug, FIXTURES / f"sample-{slug}"):
        if src.exists():
            shutil.move(str(src), str(backup / src.name))
    index = PUBLIC / "index.json"
    data = json.loads(index.read_text())
    data["samples"] = [s for s in data["samples"] if s["slug"] != slug]
    index.write_text(json.dumps(data, indent=1))


def add_to_index(index: Path, item: dict) -> None:
    """Append one sample to an existing index.json (refuses a slug that is already there)."""
    data = json.loads(index.read_text())
    if any(s["slug"] == item["slug"] for s in data["samples"]):
        sys.exit(f"{item['slug']} is already in {index}")
    data["samples"].append(item)
    index.write_text(json.dumps(data, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="*", help="slug=case_id")
    ap.add_argument("--from", dest="data", type=Path)
    ap.add_argument("--noise", type=float)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--check-leaks", action="store_true", help="exit 1 if a local-only clip is in git or a build")
    ap.add_argument("--add", action="store_true", help="add these samples to the existing index.json")
    ap.add_argument("--replace", action="store_true",
                    help="re-export these samples: their old files go to ~/CrashLens-backups/replaced-samples/")
    ap.add_argument("--notes", action="store_true", help="refresh each entry's abstention note from its verdict")
    a = ap.parse_args()
    if a.check_leaks:
        problems = find_local_clip_leaks(ROOT)
        for p in problems:
            print(p)
        print("local-only clips: none in git or the build" if not problems else f"{len(problems)} leak(s)")
        sys.exit(1 if problems else 0)
    if a.notes:
        refresh_notes()
        return
    if not (a.pairs and a.data and a.noise is not None and a.seed is not None):
        ap.error("give slug=case_id pairs with --from, --noise and --seed (or --check-leaks)")
    index = PUBLIC / "index.json"
    if a.replace:
        from datetime import datetime, timezone

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        for p in a.pairs:
            set_aside(p.split("=", 1)[0], Path.home() / "CrashLens-backups" / "replaced-samples" / stamp)
        a.add = True
    if index.exists() and not a.add:
        sys.exit(f"refusing to overwrite {index} (use --add to add samples to it)")
    items = [export(*p.split("=", 1), a.data, a.noise, a.seed) for p in a.pairs]
    if a.add:
        for it in items:
            add_to_index(index, it)
    else:
        index.write_text(json.dumps({"samples": items}, indent=1))


if __name__ == "__main__":
    main()
