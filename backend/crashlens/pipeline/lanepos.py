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
