"""Real-world evaluation helpers on synthetic inputs: automatic lane-corner proposals, dashcam degradations and the
error metrics (matching, distance buckets, lane assignment). No dataset is needed."""

from __future__ import annotations

import math

import cv2
import numpy as np
import pytest
from synth_road import PX_PER_M, TEX_X, Cam, texture

from crashlens.evaluation import degrade, lanefind, realworld
from crashlens.pipeline import reconstruct as rc


def _painted_road() -> np.ndarray:
    tex = (texture() * 0.5).astype(np.uint8)  # darker asphalt so the paint stands out
    for x in (-1.75, 1.75):
        c = int((x - TEX_X[0]) * PX_PER_M)
        cv2.rectangle(tex, (c - 2, 0), (c + 2, tex.shape[0] - 1), (235, 235, 235), -1)
    return tex


def test_lanefind_puts_the_corners_on_the_lane_lines():
    cam = Cam(width=1242, height=375, hfov=81.0, h=1.65, pitch_deg=0.5)
    pose = (0.0, 0.0, math.pi / 2)  # heading +y, along the painted lines
    img = cam.render(pose, _painted_road())
    found = lanefind.propose(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    assert found.ok, found.reason
    # Back onto the road: each corner lies on its line (x = -1.75 left, +1.75 right) within 0.2 m.
    Hinv = np.linalg.inv(cam.ground_h(pose))
    for (u, v), want in zip(found.points, (-1.75, 1.75, 1.75, -1.75)):
        g = Hinv @ np.array([u, v, 1.0])
        assert g[0] / g[2] == pytest.approx(want, abs=0.2)
    near_y = Hinv @ np.array([*found.points[0], 1.0])
    far_y = Hinv @ np.array([*found.points[3], 1.0])
    assert far_y[1] / far_y[2] > near_y[1] / near_y[2] + 3  # far pair is well beyond the near pair


def test_lanefind_says_why_when_there_is_no_paint():
    found = lanefind.propose(np.full((375, 1242), 90, np.uint8))
    assert not found.ok and found.reason


def test_degradations_change_what_they_should():
    rng = np.random.default_rng(0)
    frames = [cv2.GaussianBlur(rng.integers(0, 255, (120, 200, 3), dtype=np.uint8), (0, 0), 2) for _ in range(6)]
    assert degrade.apply(frames, 10.0, "clean")[1] == 10.0
    small, fps = degrade.apply(frames, 10.0, "scale_0.44")
    assert small[0].shape[:2] == (53, 88) and fps == 10.0
    half, fps = degrade.apply(frames, 10.0, "fps_half")
    assert len(half) == 3 and fps == 5.0
    blur, _ = degrade.apply(frames, 10.0, "motion_blur")
    assert cv2.Laplacian(blur[0], cv2.CV_64F).var() < cv2.Laplacian(frames[0], cv2.CV_64F).var()
    barrel, _ = degrade.apply(frames, 10.0, "barrel")
    assert barrel[0].shape == frames[0].shape
    assert int(barrel[0][0, 0].sum()) == 0  # the corners are pulled in: black border where nothing maps
    assert np.array_equal(barrel[0][60, 100], frames[0][60, 100])  # the centre doesn't move
    # Label boxes follow the same distortion: a point's forward map lands where the remap samples it from.
    mx, my = degrade._barrel_maps(200, 120)
    src = np.array([[mx[10, 20], my[10, 20]], [mx[100, 180], my[100, 180]]])
    assert degrade.distort_points(src, 200, 120) == pytest.approx(np.array([[20, 10], [180, 100]]), abs=1e-3)


def test_h264_heavy_is_smaller_than_clean(tmp_path):
    rng = np.random.default_rng(1)
    frames = [rng.integers(0, 255, (120, 200, 3), dtype=np.uint8) for _ in range(10)]
    a = degrade.write_video(frames, 10.0, tmp_path / "a.mp4", crf=degrade.CRF_CLEAN)
    b = degrade.write_video(frames, 10.0, tmp_path / "b.mp4", crf=degrade.CRF_HEAVY)
    assert b["kbps"] < a["kbps"]
    cap = cv2.VideoCapture(str(tmp_path / "b.mp4"))
    assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == 10


def test_match_pairs_boxes_by_overlap():
    est = [(1, (100, 100, 200, 200)), (2, (400, 100, 500, 200))]
    gt = [(7, (105, 98, 205, 202)), (8, (700, 100, 800, 200))]
    assert realworld.match(est, gt) == [(1, 7)]


def test_position_errors_are_bucketed_by_distance():
    pairs = [
        {"gt": (0.0, 5.0), "est": (0.2, 5.5)},
        {"gt": (1.0, 15.0), "est": (0.5, 14.0)},
        {"gt": (-3.0, 30.0), "est": (-3.0, 33.0)},
        {"gt": (0.0, 50.0), "est": (1.0, 45.0)},
    ]
    b = realworld.position_buckets(pairs)
    assert [x["range"] for x in b] == ["0-10 m", "10-20 m", "20-40 m", "40+ m"]
    assert b[0]["n"] == 1 and b[0]["long_mae_m"] == pytest.approx(0.5) and b[0]["lat_mae_m"] == pytest.approx(0.2)
    assert b[2]["long_median_pct"] == pytest.approx(100 * 3 / math.hypot(3, 30), abs=0.1)
    assert b[3]["long_mae_m"] == pytest.approx(5.0)


def test_lane_of_uses_the_lane_width():
    assert realworld.lane_of(0.4, 3.5) == 0
    assert realworld.lane_of(2.0, 3.5) == 1
    assert realworld.lane_of(-3.6, 3.5) == -1


def test_speed_errors_summary():
    s = realworld.speed_summary(np.array([10.0, 11.0, 0.5]), np.array([10.0, 10.0, 0.0]))
    assert s["n"] == 3 and s["mae_ms"] == pytest.approx(0.5)
    assert s["median_pct"] == pytest.approx(5.0)  # % only where truth >= 2 m/s: 0 % and 10 %


def test_oracle_camera_uses_the_true_focal_length_and_height():
    P = np.array([[721.5, 0, 609.6, 44.9], [0, 721.5, 172.9, 0.2], [0, 0, 1, 0.003]])
    cal = realworld.oracle_calibration(P, (1242, 375), cam_height=1.65)
    cam = realworld.camera_for(cal, 1242, 375)
    assert cam.f == pytest.approx(721.5) and cam.cam_height == pytest.approx(1.65)
    # A road point 15 m ahead and 2 m right projects and comes back to the same ego position.
    u, v, w = P @ np.array([2.0, 1.65, 15.0, 1.0])
    ego, ok = cam.pix_to_ego(np.array([[u / w, v / w]]))
    assert ok[0] and ego[0] == pytest.approx([2.0 + 44.9 / 721.5, 15.0], abs=0.05)


def test_realistic_calibration_follows_the_app_defaults():
    pts = [[400.0, 340.0], [840.0, 340.0], [700.0, 230.0], [540.0, 230.0]]
    cal = realworld.realistic_calibration(pts, (1242, 375))
    assert cal.width_m == realworld.APP_LANE_WIDTH_M == 3.66 and cal.hfov_deg == realworld.APP_HFOV_DEG == 110.0
    assert cal.length_m == pytest.approx(rc.length_from_lens(pts, 3.66, 1242, 375, 110.0), rel=1e-9)
    assert cal.oracle is None


def _road_with(left: str, right: str) -> np.ndarray:
    """Rendered road with the ego lane's left and right boundary drawn as dashed paint, solid paint, or a curb (a
    bright kerbstone surface beyond the line: a step, not a stripe)."""
    tex = (texture() * 0.5).astype(np.uint8)
    for x, kind in ((-1.75, left), (1.75, right)):
        c = int((x - TEX_X[0]) * PX_PER_M)
        if kind == "curb":
            side = slice(0, c) if x < 0 else slice(c, tex.shape[1])
            tex[:, side] = 200
            continue
        for r0 in range(0, tex.shape[0], 12 * PX_PER_M if kind == "dashed" else tex.shape[0]):
            r1 = r0 + (3 * PX_PER_M if kind == "dashed" else tex.shape[0])
            cv2.rectangle(tex, (c - 2, r0), (c + 2, min(r1, tex.shape[0] - 1)), (235, 235, 235), -1)
    return tex


def _view(tex) -> np.ndarray:
    cam = Cam(width=1242, height=375, hfov=81.0, h=1.65, pitch_deg=0.5)
    return cv2.cvtColor(cam.render((0.0, 0.0, math.pi / 2), tex), cv2.COLOR_BGR2GRAY)


def test_lanefind_notices_dashes():
    found = lanefind.propose(_view(_road_with("dashed", "solid")))
    assert found.ok and found.dashed == (True, False)


def test_lanefind_never_calls_a_curb_paint_and_offers_it_as_low_confidence():
    found = lanefind.propose(_view(_road_with("solid", "curb")))
    assert not found.ok and found.low_confidence
    assert "curb" in found.reason or "edge" in found.reason
    assert len(found.points) == 4  # the geometric pair, for the low-confidence path


def test_camera_for_falls_back_to_the_clicked_corners_when_snapping_breaks_the_shape(monkeypatch):
    """Like reconstruct(): if the snapped corners no longer form a valid shape, the corners as placed are used."""
    from crashlens.pipeline import reconstruct as rc

    pts = [[400.0, 340.0], [840.0, 340.0], [700.0, 230.0], [540.0, 230.0]]
    cal = realworld.realistic_calibration(pts, (1242, 375))
    bad = [[400.0, 340.0], [840.0, 340.0], [400.0, 340.0], [840.0, 340.0]]  # snapping collapsed the quad
    monkeypatch.setattr(rc, "snap_corners", lambda gray, p: (bad, 4))
    cam = realworld.camera_for(cal, 1242, 375, np.zeros((375, 1242), np.uint8))
    assert any("0 of 4 corners snapped" in w for w in cam.warnings)


def test_lanefind_picks_the_lane_the_camera_car_is_in_among_several_painted_lanes():
    """Three painted lanes (lines at -5.25, -1.75, 1.75, 5.25 m, the outer ones dashed and brighter): the pair that
    straddles the bottom-centre of the frame (the camera car's own lane) wins, not a wider or neighbouring pair."""
    tex = (texture() * 0.5).astype(np.uint8)
    for x, dashed in ((-5.25, True), (-1.75, False), (1.75, False), (5.25, True)):
        c = int((x - TEX_X[0]) * PX_PER_M)
        step = 12 * PX_PER_M if dashed else tex.shape[0]
        for r0 in range(0, tex.shape[0], step):
            r1 = r0 + (3 * PX_PER_M if dashed else tex.shape[0])
            cv2.rectangle(tex, (c - 2, r0), (c + 2, min(r1, tex.shape[0] - 1)), (245, 245, 245), -1)
    cam = Cam(width=1242, height=375, hfov=81.0, h=1.65, pitch_deg=0.5)
    pose = (0.0, 0.0, math.pi / 2)
    found = lanefind.propose(cv2.cvtColor(cam.render(pose, tex), cv2.COLOR_BGR2GRAY))
    assert found.ok and found.straddles
    Hinv = np.linalg.inv(cam.ground_h(pose))
    for (u, v), want in zip(found.points, (-1.75, 1.75, 1.75, -1.75)):
        g = Hinv @ np.array([u, v, 1.0])
        assert g[0] / g[2] == pytest.approx(want, abs=0.25)


def test_hybrid_measurement_takes_across_road_from_one_calibration_and_along_road_from_the_other():
    """Owner's rule for the across-road regression: the old corner finder for lateral position and lane, the new one
    for along-road scale. Frames the lateral calibration didn't measure are dropped, not filled in."""
    f3 = {"est": [0.5, 20.0], "raw": [0.4, 21.0], "speed": 5.0}
    f4 = {"est": [0.6, 19.0], "raw": [0.6, 19.5], "speed": 5.0}
    along = {"ego_speed": [1.0], "tracks": {"t1": {"frames": {3: f3, 4: f4}}}}
    lat = {
        "ego_speed": [9.0],
        "tracks": {"t1": {"frames": {3: {"est": [2.0, 30.0], "raw": [2.1, 31.0], "speed": 7.0}}}},
    }
    m, dropped = realworld.merge_lateral(along, lat)
    assert m["ego_speed"] == [1.0]
    assert m["tracks"]["t1"]["frames"] == {3: {"est": [2.0, 20.0], "raw": [2.1, 21.0], "speed": 5.0}}
    assert dropped == 1
    assert along["tracks"]["t1"]["frames"][3]["est"] == [0.5, 20.0]  # inputs untouched


def test_click_jitter_is_seeded_per_log_and_has_the_requested_spread():
    """Clicked-calibration error model (owner): ideal clicks plus user-like jitter, reproducible per log."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import eval_real as er

    pts = [(100.0, 600.0), (500.0, 600.0), (420.0, 400.0), (180.0, 400.0)]
    a, b = er.jitter_clicks(pts, 3.0, "log-1"), er.jitter_clicks(pts, 3.0, "log-1")
    assert a == b and a != pts and er.jitter_clicks(pts, 0.0, "log-1") == pts
    d = np.array([er.jitter_clicks(pts, 3.0, f"l{i}") for i in range(400)]) - np.array(pts)
    assert float(d.std()) == pytest.approx(3.0, rel=0.1)
