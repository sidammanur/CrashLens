"""Automatic stand-in for a user's four calibration clicks, for evaluating the REALISTIC calibration on datasets.

It looks for the two painted lines of the camera car's own lane in one frame and returns near-left, near-right,
far-right, far-left points on them, which then go through the app's own corner snapping (reconstruct.snap_one only
moves a corner onto a thin ridge of paint, never onto a curb or road edge) and calibration. It never uses the
dataset's calibration.

  * Candidate lines come from paint (thin bright stripes: a horizontal top-hat filter) and, separately, from
    intensity edges (curbs and road edges).
  * Painted pairs are tried first (innermost first); a pair is accepted when at least 3 of the 4 corners snap onto
    paint. Rows where both lines show paint place the corners, so a dashed line gets its corners on dashes.
  * Only when no painted pair works is a pair that includes an edge returned, flagged low_confidence: the
    calibration then rests on a curb or road edge and the lane width the user chose.
When nothing usable is found it says why; those sequences are listed for clicking by hand.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from ..pipeline import reconstruct as rc

PAINT_CONTRAST = 25  # the finder's own paint bar for its masks (snap_one's bar is now noise-relative, floor 12)
FAR_RATIO = 0.45  # the far pair sits where the lane looks 0.45x as wide as at the near pair (~2.2x the distance)
EDGE = 34  # px: snap_one needs 4 x its search radius (8 px at 1280 wide or more) from the picture's sides
MIN_SNAPPED = 3  # corners that must snap onto paint for a painted pair


@dataclass
class Found:
    ok: bool
    points: list[tuple[float, float]] = field(default_factory=list)
    reason: str = ""
    support_px: tuple[float, float] = (0.0, 0.0)  # length of line found on the left and right
    snapped: int = 0  # corners the app's snapping moved onto lane paint (of 4)
    dashed: tuple[bool, bool] = (False, False)  # left / right line is dashed paint
    low_confidence: bool = False  # the pair rests on a curb or road edge, not paint on both sides
    straddles: bool = False  # the lines pass either side of the bottom-centre: the camera car's own lane


def _hough(mask: np.ndarray, h: int) -> np.ndarray:
    segs = cv2.HoughLinesP(
        mask, 1, np.pi / 180, threshold=25, minLineLength=max(12, int(0.05 * h)), maxLineGap=max(6, int(0.04 * h))
    )
    return np.zeros((0, 4)) if segs is None else segs.reshape(-1, 4).astype(float)


def _masks(gray: np.ndarray, y0: int, y1: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(top-hat image, paint mask, edge mask) over the road rows."""
    h, w = gray.shape
    k = max(15, w // 40)
    top = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (k, 1)))
    paint = (top > PAINT_CONTRAST).astype(np.uint8) * 255
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
    edges[paint > 0] = 0  # paint is handled by the paint mask
    for m in (paint, edges):
        m[:y0] = 0
        m[y1:] = 0
    return top, paint, edges


def _fit(segs: np.ndarray) -> tuple[float, float, float, float, float]:
    """Weighted x = a + s*y through the segments' endpoints. Returns (a, s, support length, min y, max y)."""
    ys = np.r_[segs[:, 1], segs[:, 3]]
    xs = np.r_[segs[:, 0], segs[:, 2]]
    lens = np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1])
    wts = np.r_[lens, lens]
    A = np.c_[np.ones_like(ys), ys] * np.sqrt(wts)[:, None]
    a, s = np.linalg.lstsq(A, xs * np.sqrt(wts), rcond=None)[0]
    return float(a), float(s), float(lens.sum()), float(ys.min()), float(ys.max())


def _clusters(segs: np.ndarray, side: int, y_ref: float, cx: float, w: int) -> list[np.ndarray]:
    """Candidate lines on one side (-1 left, +1 right) as clusters of segments, innermost first (closest to the
    centre of the picture where they cross the reference row)."""
    if len(segs) == 0:
        return []
    dy = segs[:, 3] - segs[:, 1]
    dx = segs[:, 2] - segs[:, 0]
    ang = np.degrees(np.abs(np.arctan2(dy, dx)))
    ang = np.minimum(ang, 180 - ang)
    s = dx / np.where(np.abs(dy) < 1e-6, 1e-6, dy)  # dx/dy: < 0 on the left line, > 0 on the right line
    keep = (ang > 15) & (ang < 85) & (np.sign(s) == side)
    sg, ss = segs[keep], s[keep]
    ymid = (sg[:, 1] + sg[:, 3]) / 2
    xmid = (sg[:, 0] + sg[:, 2]) / 2
    x_ref = xmid + ss * (y_ref - ymid)  # each segment extended to the reference row
    cand = (x_ref < cx) if side < 0 else (x_ref > cx)
    sg, x_ref = sg[cand], x_ref[cand]
    out, tol = [], 0.04 * w
    order = np.argsort(-x_ref if side < 0 else x_ref)
    used = np.zeros(len(sg), bool)
    for i in order:
        if used[i]:
            continue
        members = (~used) & (np.abs(x_ref - x_ref[i]) < tol)
        used |= members
        out.append(sg[members])
    return out


def _painted(top: np.ndarray, a: float, s: float, ys: np.ndarray) -> np.ndarray:
    """Per row: is there paint on the line x = a + s*y (within 2 px)?"""
    h, w = top.shape
    out = np.zeros(len(ys), bool)
    for i, y in enumerate(ys):
        x = int(round(a + s * y))
        if 2 <= x < w - 2 and 0 <= y < h:
            out[i] = top[int(y), x - 2 : x + 3].max() > PAINT_CONTRAST
    return out


def _runs(flags: np.ndarray) -> list[tuple[int, int]]:
    out, start = [], None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        if not f and start is not None:
            out.append((start, i - 1))
            start = None
    if start is not None:
        out.append((start, len(flags) - 1))
    return out


def _is_dashed(flags: np.ndarray) -> bool:
    """At least two painted runs (each 3+ rows) separated by an unpainted gap of 3+ rows."""
    runs = [r for r in _runs(flags) if r[1] - r[0] >= 2]
    return any(b[0] - a[1] > 3 for a, b in zip(runs, runs[1:]))


def _try_pair(L, R, h: int, w: int, y0: int, y1: int, g32: np.ndarray, top: np.ndarray, painted_pair: bool) -> Found:
    aL, sL, supL, ylo_L, yhi_L = _fit(L)
    aR, sR, supR, ylo_R, yhi_R = _fit(R)
    sup = (supL, supR)
    if min(supL, supR) < 0.08 * h or min(yhi_L - ylo_L, yhi_R - ylo_R) < 0.06 * h:
        return Found(False, reason="too little of one of the lane lines is visible", support_px=sup)
    if abs(sL - sR) < 1e-6:
        return Found(False, reason="the two lines don't converge", support_px=sup)
    y_vp = (aR - aL) / (sL - sR)
    x_vp = aL + sL * y_vp
    # Lane lines ahead of a forward-facing camera meet near the horizon, near the middle of the picture.
    if not (0.2 * h < y_vp < y0 + 0.1 * h) or not (0.3 * w < x_vp < 0.7 * w):
        return Found(
            False, reason="the lines don't meet near the middle of the picture (not this lane)", support_px=sup
        )

    def xs(y: float) -> tuple[float, float]:
        return aL + sL * y, aR + sR * y

    ys = np.arange(int(max(y_vp + 5, y0)), y1)
    inside = np.array([EDGE < xs(y)[0] and xs(y)[1] < w - EDGE for y in ys])
    pL, pR = _painted(top, aL, sL, ys), _painted(top, aR, sR, ys)
    both = pL & pR & inside
    if painted_pair and both.any():
        y_n = float(ys[np.nonzero(both)[0].max()])  # the nearest row with paint on both lines
    else:
        cand = ys[inside & (ys <= min(yhi_L, yhi_R))]
        if not len(cand):
            return Found(False, reason="the lines leave the picture before they reach the camera", support_px=sup)
        y_n = float(cand.max())
    if y_n < y0 + 0.15 * (y1 - y0) or xs(y_n)[1] - xs(y_n)[0] < 0.15 * w:
        return Found(False, reason="the lines don't come close enough to the camera", support_px=sup)
    y_t = y_vp + FAR_RATIO * (y_n - y_vp)
    near_t = both & (np.abs(ys - y_t) <= 0.3 * (y_n - y_t))
    y_f = float(ys[np.nonzero(near_t)[0][np.argmin(np.abs(ys[near_t] - y_t))]]) if near_t.any() else float(y_t)
    y_f = max(y_f, min(ylo_L, ylo_R), y_vp + 5)
    if y_n - y_f < 15:
        return Found(False, reason="the visible stretch is too short for a near and a far pair", support_px=sup)
    pts = [(xs(y_n)[0], y_n), (xs(y_n)[1], y_n), (xs(y_f)[1], y_f), (xs(y_f)[0], y_f)]
    probs = rc.quad_problems(pts)
    if probs:
        return Found(False, pts, reason="; ".join(probs), support_px=sup)
    pts = [(float(u), float(v)) for u, v in pts]
    snapped = sum(1 for u, v in pts if rc.snap_one(g32, u, v)[1])
    dashed = (_is_dashed(pL), _is_dashed(pR))
    straddles = xs(h - 1)[0] < w / 2 < xs(h - 1)[1]  # extended to the bottom row: the camera sits between them
    if painted_pair and snapped >= MIN_SNAPPED:
        return Found(True, pts, support_px=sup, snapped=snapped, dashed=dashed, straddles=straddles)
    return Found(
        False,
        pts,
        straddles=straddles,
        reason=f"no painted lane line on both sides (only {snapped} of 4 corners on paint: a curb or road edge)",
        support_px=sup,
        snapped=snapped,
        dashed=dashed,
        low_confidence=True,
    )


def propose(gray: np.ndarray, hood_row: int | None = None, tries: int = 3) -> Found:
    """A painted pair if there is one (ok); else the best pair with a curb or road edge (low_confidence); else why
    nothing was found."""
    h, w = gray.shape[:2]
    y0 = int(0.5 * h)
    y1 = int(min(h - 10, hood_row - 4 if hood_row else h - 10))
    top, paint_m, edge_m = _masks(gray, y0, y1)
    paint, edge = _hough(paint_m, h), _hough(edge_m, h)
    g32 = gray.astype(np.float32)
    pl, pr = _clusters(paint, -1, y1, w / 2, w)[:tries], _clusters(paint, +1, y1, w / 2, w)[:tries]
    first: Found | None = None
    # Painted pairs, innermost first (the old finder's order): the first valid pair that straddles the bottom-centre
    # (the camera car's own lane) wins; corners on paint and dashes only break ties at the same rank.
    ranked = sorted(((i + j, i, j) for i in range(len(pl)) for j in range(len(pr))))
    valid: list[tuple[int, Found]] = []
    for rank, i, j in ranked:
        f = _try_pair(pl[i], pr[j], h, w, y0, y1, g32, top, painted_pair=True)
        if f.ok:
            valid.append((rank, f))
        first = first or f
    for want in (True, False):
        same = [(r, f) for r, f in valid if f.straddles == want]
        if same:
            r0 = min(r for r, _ in same)
            return max((f for r, f in same if r == r0), key=lambda f: (f.snapped, sum(f.dashed)))
    el, er = _clusters(edge, -1, y1, w / 2, w)[:tries], _clusters(edge, +1, y1, w / 2, w)[:tries]
    for L in pl + el:  # low-confidence path: at least one side is a curb or road edge
        for R in pr + er:
            if any(L is x for x in pl) and any(R is x for x in pr):
                continue  # painted pairs were tried above
            f = _try_pair(L, R, h, w, y0, y1, g32, top, painted_pair=False)
            if f.low_confidence:
                return f
            first = first or f
    if first is not None:
        return first
    if not len(paint) and not len(edge):
        return Found(False, reason="no lines in the lower half of the picture")
    side = "neither side" if not (pl or el) and not (pr or er) else "one side only"
    return Found(False, reason=f"found a line on {side}")
