"""Lane-relative position from the lane paint, free of the calibration's scale error.

The camera car's own lane lines are found in each frame (the same finder as the automatic calibration corners:
painted pairs only). A point's position across that lane at its own image row is a ratio of pixel distances along
that row, which for a flat road equals the ratio of ground distances whatever the focal length or camera height.
Units: lanes, 0 = A's lane's left line, 1 = its right line, increasing to the right; the camera car's own lane
changes are unwrapped so the coordinate stays fixed to the road (0..1 = A's lane at the start of the clip).
"""

from __future__ import annotations

import math
from collections.abc import Sequence

Points = Sequence[tuple[float, float]]  # near-left, near-right, far-right, far-left


def _x_at(p: tuple[float, float], q: tuple[float, float], v: float) -> float:
    (x0, y0), (x1, y1) = p, q
    return x0 + (x1 - x0) * (v - y0) / (y1 - y0)


def rel(points: Points, u: float, v: float) -> float:
    """Where pixel (u, v) sits across A's lane at row v (the lines extended as straight lines)."""
    nl, nr, fr, fl = points
    xl, xr = _x_at(nl, fl, v), _x_at(nr, fr, v)
    return (u - xl) / (xr - xl)


def lane_index(a_rel: Sequence[float]) -> list[int]:
    """Which lane A is in, frame by frame, from A's own fraction across the lane it is in: a jump of more than half
    a lane between consecutive measured frames is A crossing a line (its lane's lines are then the next lane's)."""
    idx, cur, last = [], 0, None
    for r in a_rel:
        if not math.isnan(r):
            if last is not None and abs(r - last) > 0.5:
                cur -= round(r - last)
            last = r
        idx.append(cur)
    return idx


def lines_in(gray, hood_row: int | None) -> Points | None:
    """A's own lane lines in one frame, painted pairs only (else None)."""
    from ..evaluation import lanefind

    f = lanefind.propose(gray, hood_row, tries=1)
    return f.points if f.ok else None


TRACK_ROWS = 14  # rows sampled between the far and near points per line
TRACK_SEARCH_FRAC = 1 / 40  # search +- this fraction of the picture width around the previous line
TRACK_MIN_ROWS = 8  # rows that must show paint for a line to count as found


def track_lines(gray, prev: Points, hood_row: int | None) -> Points | None:
    """Refit A's lane lines in this frame near their position in the previous one: on rows between the far and near
    points, the strongest paint ridge (horizontal top-hat, the finder's contrast threshold) within a small window
    around the previous line; a straight-line fit through them. None if either line has too few paint rows."""
    import cv2
    import numpy as np

    from ..evaluation.lanefind import PAINT_CONTRAST

    h, w = gray.shape[:2]
    k = max(15, w // 40)
    top = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (k, 1)))
    nl, nr, fr, fl = prev
    y_near, y_far = nl[1], fl[1]
    if hood_row is not None:
        y_near = min(y_near, hood_row - 4)
    rows = np.linspace(y_far, y_near, TRACK_ROWS)
    reach = max(6, int(w * TRACK_SEARCH_FRAC))
    fits = []
    for p, q in ((nl, fl), (nr, fr)):
        ys, xs = [], []
        for y in rows:
            yi = int(round(y))
            if not 0 <= yi < h:
                continue
            x0 = int(round(_x_at(p, q, y)))
            lo, hi = max(0, x0 - reach), min(w, x0 + reach + 1)
            if hi - lo < 3:
                continue
            seg = top[yi, lo:hi]
            j = int(np.argmax(seg))
            if seg[j] > PAINT_CONTRAST:
                a_, b_ = j, j  # the ridge's top (within 80 % of its peak), centred: the middle of the paint stripe
                while a_ > 0 and seg[a_ - 1] >= 0.8 * seg[j]:
                    a_ -= 1
                while b_ < len(seg) - 1 and seg[b_ + 1] >= 0.8 * seg[j]:
                    b_ += 1
                ys.append(y)
                xs.append(lo + (a_ + b_) / 2)
        if len(ys) < TRACK_MIN_ROWS:
            return None
        b, a = np.polyfit(ys, xs, 1)  # x = a + b y
        fits.append((a, b))
    (al, bl), (ar, br) = fits
    return [(al + bl * nl[1], nl[1]), (ar + br * nr[1], nr[1]), (ar + br * fr[1], fr[1]), (al + bl * fl[1], fl[1])]


def next_lines(gray, prev: Points | None, hood_row: int | None) -> Points | None:
    """A's lane lines in this frame: tracked from the previous frame's when there were some, else a fresh search."""
    if prev is not None and (got := track_lines(gray, prev, hood_row)) is not None:
        return got
    return lines_in(gray, hood_row)
