"""Lane-relative position: where a point sits across the camera car's own lane, from the lane lines in the image.

At one image row, ground distances across the road are proportional to pixel distances for a flat road, whatever the
focal length or camera height: the ratio is free of the calibration's scale error (owner's fix 2)."""

from __future__ import annotations

import math

import pytest

from crashlens.pipeline import lanepos

# A's lane lines: near-left (400, 700), near-right (880, 700), far-right (680, 450), far-left (600, 450)
PTS = [(400.0, 700.0), (880.0, 700.0), (680.0, 450.0), (600.0, 450.0)]


def test_fraction_across_the_lane_at_any_row():
    assert lanepos.rel(PTS, 640.0, 700.0) == pytest.approx(0.5)
    assert lanepos.rel(PTS, 400.0, 700.0) == pytest.approx(0.0)
    assert lanepos.rel(PTS, 640.0, 450.0) == pytest.approx(0.5)  # the lines extended up the image
    assert lanepos.rel(PTS, 680.0, 450.0) == pytest.approx(1.0)
    assert lanepos.rel(PTS, 760.0, 450.0) == pytest.approx(2.0)  # one lane to the right
    assert lanepos.rel(PTS, 520.0, 450.0) == pytest.approx(-1.0)


def test_unwrapping_the_camera_cars_own_lane_changes():
    # A drifts right across its right line: its fraction runs up to ~1, then the next lane's lines are found (~0)
    a = [0.5, 0.7, 0.9, 0.98, 0.04, 0.2, 0.5]
    idx = lanepos.lane_index(a)
    assert [i + r for i, r in zip(idx, a)] == pytest.approx([0.5, 0.7, 0.9, 0.98, 1.04, 1.2, 1.5])
    assert lanepos.lane_index([0.5, math.nan, 0.6]) == [0, 0, 0]


def _road(pts, w=1280, h=720):
    import cv2
    import numpy as np

    img = np.full((h, w), 90, np.uint8)
    nl, nr, fr, fl = pts
    cv2.line(img, tuple(int(c) for c in nl), tuple(int(c) for c in fl), 230, 6)
    cv2.line(img, tuple(int(c) for c in nr), tuple(int(c) for c in fr), 230, 6)
    return img


def test_lines_are_tracked_from_the_previous_frame():
    """Bounded improvement (owner): once A's lane lines are found, the next frame refits each near its previous
    position from paint ridges, instead of a fresh whole-picture search."""
    prev = PTS
    moved = [(x + 8.0, y) for x, y in PTS]  # the car drifted: lines shifted 8 px right
    got = lanepos.track_lines(_road(moved), prev, None)
    assert got is not None
    for (gx, gy), (mx, my) in zip(got, moved):
        assert gy == pytest.approx(my) and gx == pytest.approx(mx, abs=2.0)


def test_tracking_gives_up_without_paint_near_the_previous_lines():
    import numpy as np

    assert lanepos.track_lines(np.full((720, 1280), 90, np.uint8), PTS, None) is None
