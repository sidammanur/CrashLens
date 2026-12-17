"""Suggest how many lanes the road has in the camera car's direction, from the lane paint on the calibration frame.

A's own lane is the calibration rectangle (its left line is offset 0, its right line offset 1). On a flat road with
equal lanes, the line at offset k crosses each image row at xl + k * (xr - xl), so the neighbouring lines can be
checked for paint at whole-lane offsets without knowing the camera. Yellow paint is the centre line between opposing
traffic (US marking), so lanes are counted to the left of A up to it, and to the right of A up to the last painted line.

It is only a suggestion: the user confirms it on the calibration screen. When the centre line or the far side of the
road can't be seen, the count is a lower bound and says so (certain = False).
"""

from __future__ import annotations

from collections.abc import Sequence

import cv2
import numpy as np

PAINT_CONTRAST = 25  # top-hat brightness of paint over the road (the lane finder's bar)
# Yellow paint on light concrete is no brighter than the road, so it's also looked for by colour: the saturation of
# yellow-hued pixels (hue 12-40 in OpenCV's 0-180 scale) over the middle of A's own lane on the same row. Not a top-hat:
# a double yellow line with its gap is wider than the kernel, and the top-hat would erase it.
YELLOW_HUE = (12, 40)
YELLOW_CONTRAST = 60
MIN_ROWS = 8  # rows in the picture needed to judge a line
MIN_PAINTED = 0.2  # share of those rows with paint: a dashed line shows on about a third of them
MAX_LANES = 4


def _line_x(points: Sequence[Sequence[float]], k: float, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    (nlx, nly), (nrx, nry), (frx, fry), (flx, fly) = [tuple(map(float, p)) for p in points]
    xl = nlx + (flx - nlx) * (v - nly) / (fly - nly)
    xr = nrx + (frx - nrx) * (v - nry) / (fry - nry)
    return xl + k * (xr - xl), xr - xl


def _look(top: np.ndarray, ysat: np.ndarray, points, k: int) -> str:
    """'unseen' (mostly outside the picture), 'none' (no paint), 'white' or 'yellow'."""
    h, w = top.shape
    near = max(float(points[0][1]), float(points[1][1]))
    far = min(float(points[2][1]), float(points[3][1]))
    rows = np.linspace(far, min(h - 1.0, near + 0.3 * (near - far)), 40)
    xs, lane_w = _line_x(points, k, rows)
    seen = painted = 0
    yellow = []
    for v, x, lw in zip(rows, xs, lane_w):
        tol = int(max(2, 0.08 * lw))
        if not (tol <= x < w - tol) or lw <= 0:
            continue
        seen += 1
        y, xi = int(round(v)), int(round(x))
        seg = top[y, xi - tol : xi + tol + 1]
        yseg = ysat[y, xi - tol : xi + tol + 1].astype(int)
        xm = int(round(x - (k - 0.5) * lw))  # the middle of A's lane on this row: the road's own colour
        road = np.median(ysat[y, max(0, xm - tol) : xm + tol + 1]) if 0 <= xm < w else 0
        is_yellow = bool(yseg.max() - road > YELLOW_CONTRAST)
        if is_yellow or seg.max() > PAINT_CONTRAST:
            painted += 1
            yellow.append(is_yellow)
    if seen < MIN_ROWS:
        return "unseen"
    if painted < MIN_PAINTED * seen:
        return "none"
    return "yellow" if sum(yellow) > len(yellow) / 2 else "white"


def suggest(img: np.ndarray, points: Sequence[Sequence[float]], left_line: str = "unknown") -> dict:
    """{"suggested": lanes in A's direction (1-4), "certain": both sides of the count were seen, "reason": why,
    "lines": what was found at each offset}."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    k = max(15, gray.shape[1] // 40)
    top = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (k, 1)))
    if img.ndim == 3:
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        hue_ok = (hsv[..., 0] >= YELLOW_HUE[0]) & (hsv[..., 0] <= YELLOW_HUE[1])
        ysat = np.where(hue_ok, hsv[..., 1], 0).astype(np.uint8)
    else:
        ysat = np.zeros_like(gray)
    lines = {j: _look(top, ysat, points, j) for j in range(-(MAX_LANES - 1), MAX_LANES + 1)}

    # left of A, up to the centre line
    if left_line == "centre" or lines[0] == "yellow":
        left, left_sure = 0, True
    else:
        left, left_sure = 0, False
        for j in range(1, MAX_LANES):
            seen = lines[-j]
            if seen == "yellow":
                left, left_sure = j, True
                break
            if seen != "white":
                left = j - 1
                break
            left = j
    # right of A, up to the last painted line
    right, right_sure = 0, False
    for j in range(2, MAX_LANES + 1):
        seen = lines[j]
        if seen == "unseen":
            break
        if seen == "none":
            right_sure = True
            break
        right = j - 1
    n = int(min(MAX_LANES, 1 + left + right))
    certain = left_sure and right_sure
    plural = "s" if n > 1 else ""
    if certain:
        reason = f"Found the centre line and the far edge: {n} lane{plural} in your direction."
    elif not left_sure:
        reason = f"No centre line (yellow paint) found to the left: at least {n} lane{plural}. Please check."
    else:
        reason = f"The right side of the road is out of the picture: at least {n} lane{plural}. Please check."
    return {"suggested": n, "certain": certain, "reason": reason, "lines": {str(j): s for j, s in lines.items()}}
