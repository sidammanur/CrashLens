"""Is this one dashcam view, or an edited / broadcast video with several panels? (Section 3)

Every geometric step assumes one camera filling the frame (the optical centre at the frame centre, the lens
angle across the frame width, the hood at the bottom). A news composite breaks all of that, so it is detected
before analysis and the user crops to the road camera.

Cues, measured on frames sampled across the video:
  * hard panel edges: image columns / rows whose edge strength is a persistent, sharp peak in every sample (a
    picture-in-picture or split-screen border; footage itself never keeps a straight edge in the same column);
  * blurred side-fill: vertical bands with little high-frequency detail (a blurred, enlarged copy of the video
    behind a narrower picture);
  * letterbox / pillarbox bars: near-constant dark rows or columns at the edges.
A layout with more than one sharp panel, or a sharp panel beside blurred fill, is "multi_view"; bars alone are
"letterbox"; otherwise "single_view". The suggested crop is the sharp panel lowest in the frame (where a road
camera sits in every composite seen so far); the user always confirms it.
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from .decode import open_video

SAMPLES = 8
EDGE_PEAK = 4.0  # an edge column/row must be this many times the median edge strength ...
EDGE_PERSIST = 0.75  # ... in at least this share of the samples ...
EDGE_SPAN = 0.5  # ... along at least this share of the line's length. Measured on the bridge composite: its panel
# borders span 63 % and 69 % of the height, content edges (a cab's window frames) at most 7 %.
BLUR_RATIO = 0.35  # a band with less than this share of the sharpest band's detail is blurred fill
BAR_STD = 4.0  # a letterbox bar row/column barely varies
MIN_PANEL = 0.12  # panels narrower/shorter than this share of the frame are ignored (logos, tickers)


def _sample(path: Path, n: int = SAMPLES) -> list[np.ndarray]:
    cap = open_video(str(path))
    try:
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        idx = np.linspace(0, max(0, total - 1), n).astype(int) if total else range(n)
        out = []
        for i in idx:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
            ok, f = cap.read()
            if ok:
                out.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY))
        return out
    finally:
        cap.release()


def _persistent_edges(grays: list[np.ndarray], axis: int) -> list[int]:
    """Columns (axis=1) or rows (axis=0) where a straight edge is present in every sample along most of the
    image's extent: a panel border. Static content (a cab's window frame) only spans part of the height."""
    d = np.array([np.abs(np.diff(g.astype(np.float32), axis=axis)) for g in grays])
    thr = max(8.0, EDGE_PEAK * float(np.median(d)))
    persistent = (d > thr).mean(axis=0) >= EDGE_PERSIST  # an edge pixel in most samples
    span = persistent.mean(axis=0 if axis == 1 else 1)  # share of the line's length that is edge
    n = len(span)
    idx = [int(i) + 1 for i in np.nonzero(span >= EDGE_SPAN)[0] if 0.03 * n < i < 0.97 * n]  # not the frame border
    merged: list[int] = []
    for i in idx:  # adjacent boundaries are one edge
        if merged and i - merged[-1] <= 3:
            continue
        merged.append(i)
    return merged


def _bars(grays: list[np.ndarray]) -> tuple[int, int, int, int]:
    """Letterbox / pillarbox bars: (top, bottom, left, right) widths in pixels of near-constant dark edges."""
    g = np.mean([x.astype(np.float32) for x in grays], axis=0)
    sd = np.std([x.astype(np.float32) for x in grays], axis=0)
    rows = (g.mean(axis=1) < 30) & (sd.mean(axis=1) < BAR_STD) & (g.std(axis=1) < BAR_STD)
    cols = (g.mean(axis=0) < 30) & (sd.mean(axis=0) < BAR_STD) & (g.std(axis=0) < BAR_STD)

    def run(mask: np.ndarray) -> int:
        k = 0
        while k < len(mask) and mask[k]:
            k += 1
        return k

    return run(rows), run(rows[::-1]), run(cols), run(cols[::-1])


def _sharpness(grays: list[np.ndarray], x0: int, y0: int, x1: int, y1: int) -> float:
    return float(np.mean([np.abs(cv2.Laplacian(g[y0:y1, x0:x1], cv2.CV_32F)).mean() for g in grays]))


def analyse(grays: list[np.ndarray]) -> dict:
    h, w = grays[0].shape
    top, bottom, left, right = _bars(grays)
    v_edges = _persistent_edges(grays, axis=1)
    xs = sorted({left, *[x for x in v_edges if left < x < w - right], w - right})
    columns = [(a, b) for a, b in zip(xs, xs[1:]) if b - a >= MIN_PANEL * w]
    panels = []
    for a, b in columns:
        sub = [g[:, a:b] for g in grays]
        h_edges = [y for y in _persistent_edges(sub, axis=0) if top < y < h - bottom]
        ys = sorted({top, *h_edges, h - bottom})
        for c, d in zip(ys, ys[1:]):
            if d - c >= MIN_PANEL * h:
                panels.append(
                    {"x": a, "y": c, "w": b - a, "h": d - c, "sharpness": round(_sharpness(grays, a, c, b, d), 2)}
                )
    best = max((p["sharpness"] for p in panels), default=0.0)
    for p in panels:
        p["blurred"] = bool(p["sharpness"] < BLUR_RATIO * best)
    sharp = [p for p in panels if not p["blurred"]]
    bars = any(v > 0.02 * (h if i < 2 else w) for i, v in enumerate((top, bottom, left, right)))
    # A lone full-width horizontal split is not enough: a level horizon looks the same. Multi-view needs vertical
    # panel borders or blurred fill (a top/bottom split-screen without either is missed; see docs/edge-cases.md).
    vertical_split = len(columns) > 1 or any(p["blurred"] for p in panels)
    if vertical_split and (len(sharp) > 1 or (sharp and len(panels) > len(sharp))):
        road = max(sharp, key=lambda p: (p["y"] + p["h"], p["w"] * p["h"]))
        kind = "multi_view"
        reason = (
            f"{len(sharp)} sharp panel(s)"
            + (f" and {len(panels) - len(sharp)} blurred fill band(s)" if len(panels) > len(sharp) else "")
            + " detected"
        )
    elif bars:
        road = {"x": left, "y": top, "w": w - left - right, "h": h - top - bottom}
        kind, reason = "letterbox", f"black bars (top {top}, bottom {bottom}, left {left}, right {right} px)"
    else:
        road, kind, reason = None, "single_view", "one camera view fills the frame"
    crop = None if road is None else {k: int(road[k]) for k in ("x", "y", "w", "h")}
    band = [round(_sharpness(grays, int(i * w / 16), 0, int((i + 1) * w / 16), h), 2) for i in range(16)]
    return {
        "kind": kind,
        "panels": panels,
        "suggested_crop": crop,
        "reason": reason,
        "evidence": {"v_edges": v_edges, "bars": [top, bottom, left, right], "band_hf": band},
    }


def detect(path: Path, sha: str) -> dict:
    grays = _sample(path)
    if not grays:
        return {
            "evidence_sha256": sha,
            "kind": "single_view",
            "panels": [],
            "suggested_crop": None,
            "reason": "no frames could be sampled",
            "evidence": {},
        }
    return {"evidence_sha256": sha, **analyse(grays)}


def get(case_dir: Path) -> dict:
    """layout.json, computed on first use (cases ingested before layout detection existed)."""
    from .ingest import find_original
    from .status import write_json_atomic

    p = case_dir / "layout.json"
    meta = json.loads((case_dir / "case.json").read_text())
    if p.is_file():
        cached = json.loads(p.read_text())
        if cached.get("evidence_sha256") == meta["evidence_sha256"]:
            return cached
    out = detect(find_original(case_dir), meta["evidence_sha256"])
    write_json_atomic(p, out)
    return out


REFUSAL = (
    "This looks like an edited or broadcast video with multiple views (multi-view broadcast layout). "
    "Crop to the road camera to continue."
)


def needs_crop(lay: dict) -> bool:
    return lay.get("kind") == "multi_view"
