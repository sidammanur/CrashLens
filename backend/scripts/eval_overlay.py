"""Own-speed error against the dashcam's burned-in GPS speed overlay (make eval-overlay).

Ground truth here is the speed the camera itself printed on the video, read by OCR. It is NOT KITTI and is reported
separately, labelled "vs dashcam GPS overlay". The clips stay local: a gitignored config names the folder
(validation/overlay_clips.json, copy validation/overlay_clips.example.json), nothing from it is committed, and results
name clips only by a short SHA-256 prefix.

Each clip must first be analysed and calibrated in the app (upload, impact, crop if needed, four clicks, the other
vehicle); this script finds those cases by the clip's SHA-256, re-runs the current pipeline on a temporary copy, and
compares the reconstructed own speed with the overlay readings before the impact. A case calibrated with "scale from
overlay speed" is excluded (its overlay is calibration, not validation), as is any clip with < 3 overlay readings.

  backend/.venv/bin/python backend/scripts/eval_overlay.py        # results/eval_overlay_<sha>.{json,md}
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import numpy as np  # noqa: E402

CONFIG = BACKEND.parent / "validation" / "overlay_clips.json"
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
MPH = 2.23694


def compare(scene: dict, overlay: dict | None, t_end: float) -> dict | None:
    """Per clip: overlay readings before t_end vs the reconstructed own speed at the same times."""
    track = scene["vehicles"][0]["track"]
    t = np.array([p["t"] for p in track])
    sp = np.array([p["speed"] for p in track]) * MPH
    pts = [
        (s["t"], s["speed_mph"])
        for s in (overlay or {}).get("samples", [])
        if s.get("speed_mph") is not None and s["t"] < t_end
    ]
    if len(pts) < 3:
        return None
    ov = np.array([v for _, v in pts])
    rec = np.interp([x for x, _ in pts], t, sp)
    err = rec - ov
    pct = np.abs(err) / np.maximum(ov, 1.0) * 100
    return {
        "overlay_readings": len(pts),
        "overlay_mph_median": round(float(np.median(ov)), 1),
        "reconstructed_mph_median": round(float(np.median(rec)), 1),
        "mae_mph": round(float(np.mean(np.abs(err))), 2),
        "median_pct": round(float(np.median(pct)), 1),
        "bias_mph": round(float(np.mean(err)), 2),
    }


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    from crashlens import known_clips, store
    from crashlens.evaluation import provenance
    from crashlens.pipeline import run

    if not CONFIG.is_file():
        sys.exit(f"no config: copy validation/overlay_clips.example.json to {CONFIG} and set clips_dir")
    clips_dir = Path(json.loads(CONFIG.read_text())["clips_dir"]).expanduser()
    clips = sorted(p for p in clips_dir.iterdir() if p.suffix.lower() in VIDEO_EXT)
    header = provenance.header("python scripts/eval_overlay.py")
    by_sha: dict[str, Path] = {}
    for cd in sorted((store.DATA_DIR / "cases").iterdir(), key=lambda p: p.stat().st_mtime):
        meta_p = cd / "case.json"
        if meta_p.is_file() and (cd / "calibration.json").is_file():
            by_sha[json.loads(meta_p.read_text())["evidence_sha256"]] = cd  # most recent calibrated case wins
    known_clips.build = lambda *a, **k: None  # measure the real pipeline, never a hand-checked demo reconstruction
    rows, excluded = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for clip in clips:
            sha = _sha(clip)
            tag = sha[:12]
            cd = by_sha.get(sha)
            if cd is None:
                excluded.append({"clip": tag, "reason": "not analysed and calibrated in the app yet"})
                continue
            if json.loads((cd / "calibration.json").read_text()).get("scale_from_overlay"):
                excluded.append(
                    {
                        "clip": tag,
                        "reason": "scale calibrated from overlay speed: the overlay is calibration, not validation",
                    }
                )
                continue
            dst = Path(tmp) / cd.name
            shutil.copytree(cd, dst, ignore=shutil.ignore_patterns("debug"))
            for f in ("scene.json", "facts.json", "recon.json"):
                (dst / f).unlink(missing_ok=True)
            run.reconstruct_and_judge(dst)
            st = json.loads((dst / "status.json").read_text())
            if st["stage"] != "done":
                excluded.append({"clip": tag, "reason": f"pipeline did not finish: {st['message'][:120]}"})
                continue
            scene = json.loads((dst / "scene.json").read_text())
            ov = json.loads((dst / "overlay.json").read_text()) if (dst / "overlay.json").is_file() else None
            c = compare(scene, ov, float(scene["impact"]["t"]) - 0.3)
            if c is None:
                excluded.append({"clip": tag, "reason": "fewer than 3 overlay speed readings before the impact"})
                continue
            rows.append({"clip": tag, "case": cd.name, **c})
    summary = {
        "clips": len(rows),
        "excluded": len(excluded),
        "mae_mph": round(float(np.mean([r["mae_mph"] for r in rows])), 2) if rows else None,
        "median_pct": round(float(np.median([r["median_pct"] for r in rows])), 1) if rows else None,
        "worst_pct": max((r["median_pct"] for r in rows), default=None),
    }
    payload = {
        **header,
        "kind": "own speed vs dashcam GPS overlay (OCR)",
        "label": "vs dashcam GPS overlay",
        "rows": rows,
        "excluded": excluded,
        "summary": summary,
    }
    md = [
        "# Own speed vs dashcam GPS overlay",
        "",
        f"- git `{header['git_sha']}` · {header['created_at']} · not KITTI: ground truth = the speed each camera "
        "printed "
        "on its video, read by on-device OCR (lags GPS by ~0.5-1 s, 1 mph steps)",
        f"- **{summary['clips']} clips: mean absolute error {summary['mae_mph']} mph, median {summary['median_pct']} "
        "%, "
        f"worst clip {summary['worst_pct']} %**; {summary['excluded']} excluded (below)",
        "",
        "| Clip (SHA-256 prefix) | Readings | Overlay median (mph) | Reconstructed median (mph) | MAE (mph) | Median "
        "% | Bias (mph) |",
        "|---|---|---|---|---|---|---|",
        *[
            f"| {r['clip']} | {r['overlay_readings']} | {r['overlay_mph_median']} | {r['reconstructed_mph_median']} | "
            f"{r['mae_mph']} | {r['median_pct']} | {r['bias_mph']} |"
            for r in rows
        ],
        "",
        "| Excluded clip | Reason |",
        "|---|---|",
        *[f"| {e['clip']} | {e['reason']} |" for e in excluded],
    ]
    path = provenance.write_results("eval_overlay", payload, "\n".join(md) + "\n")
    print(f"wrote {path}")
    print(md[3])


if __name__ == "__main__":
    main()
