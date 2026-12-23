"""Thumbnails for the local home screen's samples (frontend/public/samples/<slug>/thumb.jpg): a frame of the footage
where both cars are in view, i.e. A's hood and car B's tracked box. Same moment rule as the viewer's opening frame
(frontend/src/lib/viewer.ts openingFrame): half a second before the impact, stepping back 0.1 s until car B's box is
present in the readings.

    .venv/bin/python scripts/sample_thumbs.py
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2

SAMPLES = Path(__file__).resolve().parents[2] / "frontend" / "public" / "samples"
WIDTH = 640


def moment(readings: dict, impact_t: float, lead: float = 0.5, step: float = 0.1) -> float:
    boxed = {round(f["t"], 1) for f in readings["frames"] if f.get("b")}
    t = impact_t - lead
    while t >= 0:
        if round(t, 1) in boxed:
            return round(t, 2)
        t -= step
    return max(0.0, impact_t - lead)


def thumb(slug: str) -> Path:
    d = SAMPLES / slug
    scene = json.loads((d / "scene.json").read_text())
    t = moment(json.loads((d / "readings.json").read_text()), scene["impact"]["t"])
    cap = cv2.VideoCapture(str(d / "footage.mp4"))
    cap.set(cv2.CAP_PROP_POS_MSEC, (t + (scene.get("clip_offset_s") or 0.0)) * 1000)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise SystemExit(f"{slug}: no frame at {t} s")
    h, w = frame.shape[:2]
    out = d / "thumb.jpg"
    small = cv2.resize(frame, (WIDTH, round(h * WIDTH / w)), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(out), small, [cv2.IMWRITE_JPEG_QUALITY, 80])
    print(f"{slug}: {t} s -> {out.relative_to(SAMPLES.parents[2])}")
    return out


if __name__ == "__main__":
    for s in json.loads((SAMPLES / "index.json").read_text())["samples"]:
        thumb(s["slug"])
