"""THE OLD (v1) CORNER FINDER, as of 0d32a01, kept unchanged for the across-road part of the hybrid calibration
(owner's rule: if the new finder still regresses across the road, use the old one for lateral/lane and the new one
for along-road scale). The current finder is lanefind.py.

Automatic stand-in for a user's four calibration clicks, for evaluating the REALISTIC calibration on datasets.

It looks for the two painted lines of the camera car's own lane in one frame (bright thin paint, straight segments
converging ahead), and returns near-left, near-right, far-right, far-left points on them, which then go through
the app's own corner snapping (reconstruct.snap_corners) and calibration. It never uses the dataset's calibration.
When it can't find both lines it says why; those sequences are listed for clicking by hand.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from ..pipeline import reconstruct as rc

PAINT_CONTRAST = 25  # the finder's own paint bar for its masks (snap_one's bar is now noise-relative, floor 12)
FAR_RATIO = 0.45  # the far pair sits where the lane looks 0.45x as wide as at the near pair (~2.2x the distance)
EDGE = 34  # px: snap_one needs 4 x its search radius (8 px at 1280 wide or more) from the picture's sides


@dataclass
class Found:
    ok: bool
    points: list[tuple[float, float]] = field(default_factory=list)
    reason: str = ""
    support_px: tuple[float, float] = (0.0, 0.0)  # painted length found on the left and right line
    snapped: int = 0  # corners the app's snapping moved onto lane paint (of 4)


def _segments(gray: np.ndarray, y0: int, y1: int) -> np.ndarray:
    h, w = gray.shape
    k = max(15, w // 40)
    top = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (k, 1)))
    mask = (top > PAINT_CONTRAST).astype(np.uint8) * 255
    mask[:y0] = 0
    mask[y1:] = 0
    segs = cv2.HoughLinesP(
        mask, 1, np.pi / 180, threshold=25, minLineLength=max(12, int(0.05 * h)), maxLineGap=max(6, int(0.04 * h))
    )
    return np.zeros((0, 4)) if segs is None else segs.reshape(-1, 4).astype(float)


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


MIN_SNAPPED = 3  # a curb, road edge or kerbstone has no paint at the corners: the app's snapping won't move them


def _try_pair(left: np.ndarray, right: np.ndarray, h: int, w: int, y0: int, y1: int, g32: np.ndarray) -> Found:
    aL, sL, supL, ylo_L, yhi_L = _fit(left)
    aR, sR, supR, ylo_R, yhi_R = _fit(right)
    sup = (supL, supR)
    if min(supL, supR) < 0.08 * h or min(yhi_L - ylo_L, yhi_R - ylo_R) < 0.06 * h:
        return Found(False, reason="too little paint on one of the lane lines", support_px=sup)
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

    y_n = min(yhi_L, yhi_R, y1)  # the lower end of the paint seen on both lines
    while y_n > y0 and not (EDGE < xs(y_n)[0] and xs(y_n)[1] < w - EDGE):
        y_n -= 2
    if y_n < y0 + 0.35 * (y1 - y0) or xs(y_n)[1] - xs(y_n)[0] < 0.2 * w:
        return Found(False, reason="the painted lines don't come close enough to the camera", support_px=sup)
    y_f = max(y_vp + FAR_RATIO * (y_n - y_vp), min(ylo_L, ylo_R))
    if y_n - y_f < 15:
        return Found(False, reason="the painted stretch is too short for a near and a far pair", support_px=sup)
    pts = [(xs(y_n)[0], y_n), (xs(y_n)[1], y_n), (xs(y_f)[1], y_f), (xs(y_f)[0], y_f)]
    probs = rc.quad_problems(pts)
    if probs:
        return Found(False, pts, reason="; ".join(probs), support_px=sup)
    snapped = sum(1 for u, v in pts if rc.snap_one(g32, u, v)[1])
    if snapped < MIN_SNAPPED:
        return Found(
            False,
            pts,
            reason=f"only {snapped} of 4 corners are on lane paint (curb or road edge?)",
            support_px=sup,
            snapped=snapped,
        )
    return Found(True, [(float(u), float(v)) for u, v in pts], support_px=sup, snapped=snapped)


def propose(gray: np.ndarray, hood_row: int | None = None, tries: int = 3) -> Found:
    h, w = gray.shape[:2]
    y0 = int(0.5 * h)
    y1 = int(min(h - 10, hood_row - 4 if hood_row else h - 10))
    segs = _segments(gray, y0, y1)
    if len(segs) == 0:
        return Found(False, reason="no painted line segments in the lower half of the picture")
    lefts = _clusters(segs, -1, y1, w / 2, w)[:tries]
    rights = _clusters(segs, +1, y1, w / 2, w)[:tries]
    if not lefts or not rights:
        side = "neither side" if not lefts and not rights else "one side only"
        return Found(False, reason=f"found paint on {side}")
    g32 = gray.astype(np.float32)
    first: Found | None = None
    for L in lefts:  # innermost pairs first
        for R in rights:
            f = _try_pair(L, R, h, w, y0, y1, g32)
            if f.ok:
                return f
            first = first or f
    assert first is not None
    return first
