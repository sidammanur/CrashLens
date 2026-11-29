"""The debug-case tool's geometry must agree with the pipeline's, or its overlays would mislead."""

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import debug_case as D  # noqa: E402
from crashlens.pipeline import reconstruct as R  # noqa: E402

W, H_PX, HFOV, CAM_H = 1280, 720, 110.0, 1.32


def _project(x: float, y: float, z: float = 0.0) -> tuple[float, float]:
    """Level pinhole camera at (0, -5, CAM_H) looking along +y (rectangle metres, z up), principal point centred."""
    f = (W / 2) / math.tan(math.radians(HFOV) / 2)
    xc, yc, zc = x, CAM_H - z, y + 5.0
    return W / 2 + f * xc / zc, H_PX / 2 + f * yc / zc


def _cam():
    corners = [(0, 0), (3.66, 0), (3.66, 12.19), (0, 12.19)]
    H = R.homography([_project(x, y) for x, y in corners], 3.66, 12.19)
    return R.solve_camera(H, W, H_PX)


def test_ground_grid_and_3d_projection_agree_with_the_pipeline_homography():
    cam = _cam()
    assert cam.focal_source == "homography" and abs(cam.cam_height - CAM_H) < 0.02
    pts = np.array([[1.0, 4.0], [-2.0, 20.0], [5.0, 35.0]])
    px = D.rect_to_px(cam.H, pts)
    back, _ = R.apply_h(cam.H, px)
    assert np.allclose(back, pts, atol=1e-6)  # rect_to_px is the exact inverse of the pipeline's projection
    assert D.on_road_side(cam.H, cam.w_sign, px).all()
    krc = D.camera_pose(cam)
    px3, front = D.project3d(krc, np.c_[pts, np.zeros(3)])
    assert front.all() and np.allclose(px3, px, atol=0.5)  # the 3D model reproduces the ground plane
    top, _ = D.project3d(krc, np.array([[1.0, 4.0, 1.5]]))
    assert np.allclose(top[0], _project(1.0, 4.0, 1.5), atol=0.5)  # and heights above it


def test_horizon_and_vanishing_point_of_a_level_camera():
    cam = _cam()
    (x0, y0), (x1, y1) = D.horizon(cam.H, W)
    assert abs(y0 - H_PX / 2) < 0.5 and abs(y1 - H_PX / 2) < 0.5  # level camera: horizon through the centre row
    vx, vy = D.vanishing_point(cam.H)
    assert abs(vx - W / 2) < 0.5 and abs(vy - H_PX / 2) < 0.5
    lines = D.grid_lines(cam.H, cam.w_sign)
    assert lines and all((poly[:, 1] > H_PX / 2).all() for poly, _ in lines)  # grid only below the horizon


def test_world_to_ego_follows_the_camera_car():
    pose = np.array([2.0, 10.0, math.pi / 2])  # 2 m right, 10 m ahead of the start, facing the start direction
    assert np.allclose(D.world_to_ego(pose, np.array([2.0, 15.0])), [[0.0, 5.0]])
    turned = np.array([0.0, 0.0, math.pi])  # facing the start's left
    assert np.allclose(D.world_to_ego(turned, np.array([-3.0, 0.0])), [[0.0, 3.0]], atol=1e-9)


def test_taps_restore_every_wrapped_function():
    before = {n: getattr(R, n) for n in ("snap_corners", "solve_camera", "kalman_smooth", "measure_other")}
    t = D.Taps()
    t.install()
    assert R.solve_camera is not before["solve_camera"]
    t.remove()
    assert all(getattr(R, n) is f for n, f in before.items())


def test_corner_report_explains_a_corner_on_bare_road():
    gray = np.full((200, 400), 90, np.uint8)
    gray[:, 198:203] = 230  # one painted line at x = 200
    rep = D.corner_report(gray, [(200.0, 100.0), (300.0, 100.0), (150.0, 60.0), (100.0, 60.0)],
                          [(200.0, 100.0), (300.0, 100.0), (150.0, 60.0), (100.0, 60.0)])
    assert "no bright paint" in rep[1]["reason"] and rep[1]["paint_contrast"] < 25
