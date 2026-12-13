"""Corner snapping finds lane paint by colour and shape, with a contrast threshold set by the clip's own road noise and
a search radius set by the picture's resolution and blur (owner's bridge-clip report: corners on a clearly visible
double yellow centre line did not snap because yellow on grey asphalt has little luminance contrast)."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from crashlens.pipeline import reconstruct as rc

ROAD_BGR = (118, 120, 122)  # grey asphalt
YELLOW_BGR = (40, 150, 165)  # luminance ~139 vs road ~120: under the old fixed 25


def _road(h=360, w=640, noise=3.0, seed=0):
    rng = np.random.default_rng(seed)
    img = np.empty((h, w, 3), np.float32)
    img[:] = ROAD_BGR
    img += rng.normal(0, noise, (h, w, 1))
    return img


def _u8(img):
    return np.clip(img, 0, 255).astype(np.uint8)


def _jpeg(img, q):
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, q])
    assert ok
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def test_yellow_paint_with_low_luminance_contrast_snaps_by_colour():
    img = _road()
    img[:, 196:199] = YELLOW_BGR  # a double yellow centre line: two 3-px stripes, 3 px apart
    img[:, 202:205] = YELLOW_BGR
    img = _u8(img)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    assert float(gray[:, 196:199].mean()) - float(gray[:, :150].mean()) < 25  # luminance alone: below the old bar
    (u, _), moved, why, _ = rc.snap_one(rc.paint_image(img), 193.0, 180.0)
    assert moved, why
    assert u == pytest.approx(200.0, abs=1.5)  # the centre of the double line


def test_white_dash_survives_blur_and_heavy_compression():
    img = _road(noise=4.0)
    cv2.rectangle(img, (400, 150), (404, 210), (225, 225, 225), -1)  # a dash, near (bottom) edge at row 210
    img = _jpeg(cv2.GaussianBlur(_u8(img), (0, 0), 1.2), 15)
    pts, moved = rc.snap_corners(img, [(397.0, 207.0)])
    assert moved == 1
    (u, v), = pts
    assert u == pytest.approx(402.0, abs=1.5)
    assert v == pytest.approx(210.5, abs=2.0)


def test_the_contrast_bar_follows_the_road_noise():
    """Bare noisy road (no paint) must not snap, and the reason states the bar this road needed."""
    rep = rc.corner_report(_u8(_road(noise=9.0, seed=3)), [(300.0, 200.0)])
    assert not rep[0]["snapped"]
    needs = float(rep[0]["reason"].split("needs ")[1].rstrip(")"))
    assert needs > rc.MIN_PAINT_CONTRAST  # noisier road -> higher bar than the floor
    quiet = rc.corner_report(_u8(_road(noise=1.0, seed=3)), [(300.0, 200.0)])
    assert float(quiet[0]["reason"].split("needs ")[1].rstrip(")")) == pytest.approx(rc.MIN_PAINT_CONTRAST)


def test_curbs_and_wide_bands_still_do_not_snap_in_colour():
    img = _road(noise=1.0)
    img[:, 300:] = (200, 200, 200)  # a step: road edge / curb
    _, moved, why, _ = rc.snap_one(rc.paint_image(_u8(img)), 297.0, 180.0)
    assert not moved and "curb or road edge" in why


def test_search_radius_grows_for_low_resolution_blurry_pictures():
    sharp = _road(720, 1280, noise=1.0)
    for x in (400, 880):
        sharp[:, x : x + 8] = (230, 230, 230)
    sharp = _u8(sharp)
    assert rc.snap_window(rc.paint_image(sharp)) == 8
    soft = cv2.GaussianBlur(cv2.resize(sharp, (640, 360), interpolation=cv2.INTER_AREA), (0, 0), 1.5)
    assert rc.snap_window(rc.paint_image(soft)) > 8


BRIDGE = Path(__file__).resolve().parents[1] / "data" / "cases" / "3c9a00710552"


@pytest.mark.skipif(not BRIDGE.is_dir(), reason="the owner's bridge clip is not on this machine (never committed)")
def test_bridge_clip_frame0_corners_on_the_double_yellow_snap():
    """The owner's clicks on frame 0 of case 3c9a00710552 (cropped 640x361 road view): corners 1 and 4 on the double
    yellow centre line, 2 and 3 on the white lane line to the right. Only frame 0 is read; nothing is evaluated."""
    fr = json.loads((BRIDGE / "frames.json").read_text())
    img = cv2.imread(str(next(BRIDGE.glob("frames-*")) / fr["frames"][0]["file"]), cv2.IMREAD_COLOR)
    # The exact click positions were not saved (the case is still awaiting calibration): these are placed as reported,
    # a few px off the paint: 1 and 4 on the double yellow, 2 on a white dash, 3 on the dash that reported contrast 17.
    clicks = [(207.0, 300.0), (425.0, 300.0), (380.0, 214.0), (253.0, 215.0)]
    rep = rc.corner_report(img, clicks)
    assert rep[0]["snapped"], rep[0]
    assert rep[3]["snapped"], rep[3]
    assert rep[2]["snapped"], rep[2]


def test_a_very_blurred_stripe_does_not_crash_the_along_line_step(monkeypatch):
    """KITTI/AV2 eval crash (argmax of an empty sequence in snap_one): a stripe measured as blurred over more rows than
    the search window made the along-line edge span longer than the column it searches."""
    g = np.full((200, 400), 70.0, np.float32)
    g[60:120, 196:204] = 230.0  # a dash ending at row 120
    monkeypatch.setattr(rc, "edge_spread", lambda *a: 12.0)  # blur wider than the 8-px window
    (u, v), moved, _, _ = rc.snap_one(g, 199.0, 118.0)  # must not raise
    assert moved and u == pytest.approx(199.5, abs=1.0)
