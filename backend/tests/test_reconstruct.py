"""Reconstruction geometry against exact synthetic answers (no YOLO, no Blender)."""

import math

import numpy as np
import pytest

from crashlens.pipeline import reconstruct as rc
from crashlens.schemas import DetFrame, DetObject, Detections, TrackSummary
from synth_road import Cam, texture, write_frames

LANE = 3.66
CYCLE = 12.19


def lane_rect_clicks(cam: Cam, pose, y0=10.0):
    world = np.array([[0, y0, 0], [LANE, y0, 0], [LANE, y0 + CYCLE, 0], [0, y0 + CYCLE, 0]], dtype=float)
    return cam.project(pose, world).tolist()


def test_homography_maps_the_clicked_rectangle_and_rejects_bad_shapes():
    pts = [[100, 400], [500, 400], [420, 250], [180, 250]]
    H = rc.homography(pts, 3.66, 12.19)
    g, _ = rc.apply_h(H, np.array(pts, dtype=float))
    assert np.allclose(g, [[0, 0], [3.66, 0], [3.66, 12.19], [0, 12.19]], atol=1e-6)
    with pytest.raises(rc.ReconstructionError):
        rc.homography([[100, 400], [420, 250], [500, 400], [180, 250]], 3.66, 12.19)  # self-intersecting
    with pytest.raises(rc.ReconstructionError):
        rc.homography([[1, 1], [2, 1], [2, 2], [1, 2]], 3.66, 12.19)  # tiny


@pytest.mark.parametrize("pitch,hfov", [(2.0, 100.0), (5.0, 120.0), (0.5, 90.0)])
def test_camera_recovered_from_one_lane_rectangle(pitch, hfov):
    cam = Cam(hfov=hfov, pitch_deg=pitch, h=1.35)
    pose = (LANE / 2, 0.0, math.pi / 2)
    H = rc.homography(lane_rect_clicks(cam, pose), LANE, CYCLE)
    c = rc.solve_camera(H, cam.w, cam.h_px)
    assert c.focal_source == "homography"
    assert c.f == pytest.approx(cam.f, rel=0.03)
    assert c.cam_height == pytest.approx(1.35, abs=0.05)
    # camera ground point in rectangle coords: (1.83, 0.9 - 10)
    assert c.foot == pytest.approx([LANE / 2, 0.9 - 10.0], abs=0.15)
    assert c.fwd == pytest.approx([0, 1], abs=0.02)


def test_projected_point_lands_where_it_is():
    cam = Cam()
    pose = (LANE / 2, 0.0, math.pi / 2)
    c = rc.solve_camera(rc.homography(lane_rect_clicks(cam, pose), LANE, CYCLE), cam.w, cam.h_px)
    target = np.array([[5.0, 25.0, 0.0]])  # 5 m east, 25 m north of the origin
    ego, ok = c.pix_to_ego(cam.project(pose, target))
    assert ok[0]
    # ego frame: x right of the camera, y ahead of the camera (camera at (1.83, 0.9))
    assert ego[0] == pytest.approx([5.0 - LANE / 2, 25.0 - 0.9], abs=0.1)


def _drive(n, speed, yaw_rate=0.0, fps=10):
    poses, x, y, h = [], LANE / 2, 0.0, math.pi / 2
    for _ in range(n):
        poses.append((x, y, h))
        x += speed / fps * math.cos(h)
        y += speed / fps * math.sin(h)
        h += yaw_rate / fps
    return poses


@pytest.mark.parametrize("speed,yaw_rate", [(15.0, 0.0), (8.0, math.radians(12))])
def test_ego_motion_recovers_speed_and_turn(tmp_path, speed, yaw_rate):
    cam, tex = Cam(), texture()
    poses = _drive(16, speed, yaw_rate)
    paths = write_frames(tmp_path, cam, poses, tex)
    c = rc.solve_camera(rc.homography(lane_rect_clicks(cam, poses[0]), LANE, CYCLE), cam.w, cam.h_px)
    mask = rc.make_bev(c, rc.lane_lateral_range(c, LANE, CYCLE))
    import cv2

    gray = [cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2GRAY) for p in paths]
    steps = [rc.ego_step(gray[i], gray[i + 1], c, mask) for i in range(len(gray) - 1)]
    assert sum(s.ok for s in steps) >= len(steps) - 1
    est, ok = rc.integrate_ego(steps, 10)
    dist = float(np.hypot(*(est[-1, :2] - est[0, :2])))
    true = speed * (len(poses) - 1) / 10
    assert dist == pytest.approx(true, rel=0.04)
    turned = math.degrees(est[-1, 2] - est[0, 2])
    assert turned == pytest.approx(math.degrees(yaw_rate) * 1.5, abs=2.0)


def _crossing_case(tmp_path):
    """A northbound at 14 m/s; B eastbound at 9 m/s crossing 30 m ahead."""
    cam, tex = Cam(), texture()
    n, fps = 40, 10
    a_poses = _drive(n, 14.0)
    b = [(-36.0 + 9.0 * k / fps, 42.0 - LANE / 2, 0.0) for k in range(n)]
    paths = write_frames(tmp_path, cam, a_poses, tex)
    frames = []
    for k in range(n):
        objs = []
        bx, by, bh = b[k]
        x1, y1, x2, y2 = cam.bbox(a_poses[k], bx, by, bh)
        ahead = (by - a_poses[k][1]) > 3
        if ahead and x2 > 0 and x1 < cam.w and y2 < cam.h_px:
            objs.append(DetObject(track=7, cls="car", bbox=(x1, y1, x2, y2), conf=0.9))
        frames.append(DetFrame(i=k, t=k / fps, objects=objs))
    seen = [f.i for f in frames if f.objects]
    dets = Detections(
        evidence_sha256="0" * 64,
        fps=fps,
        width=cam.w,
        height=cam.h_px,
        model="synthetic",
        frames=frames,
        tracks=[TrackSummary(track=7, cls="car", first=seen[0], last=seen[-1], n=len(seen), mean_conf=0.9)],
    )
    return cam, a_poses, b, paths, dets


def test_reconstruct_recovers_the_other_vehicle(tmp_path):
    cam, a_poses, b, paths, dets = _crossing_case(tmp_path)
    # B leaves the view 1.4 s before impact, so it is not a plausible automatic pick: the user taps it (frame 12)
    box = next(o.bbox for o in dets.frames[12].objects)
    tap = (12, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    rec = rc.reconstruct(
        case_id="t1",
        sha="0" * 64,
        location_type="multilane_road",
        fps=10,
        clip_start_s=0.0,
        impact_t_clip=3.0,
        frame_paths=paths,
        dets=dets,
        points=lane_rect_clicks(cam, a_poses[0]),
        width_m=LANE,
        length_m=CYCLE,
        tap=tap,
    )
    sc = rec.scene
    a, bb = sc["vehicles"][0]["track"], sc["vehicles"][1]["track"]
    assert rec.other_track == 7
    a_speed = np.median([p["speed"] for p in a if p["t"] < 2.5])
    assert a_speed == pytest.approx(14.0, rel=0.05)
    b_speed = np.median([p["speed"] for p in bb if 0.5 < p["t"] < 2.5])
    assert b_speed == pytest.approx(9.0, rel=0.15)
    # B relative to A (alignment-invariant), compared with the truth at t = 1.5 s
    k = 15
    rel_true = np.array([b[k][0] - a_poses[k][0], b[k][1] - a_poses[k][1]])
    pa = next(p for p in a if abs(p["t"] - 1.5) < 1e-6)
    pb = next(p for p in bb if abs(p["t"] - 1.5) < 1e-6)
    assert np.hypot(*(np.array([pb["x"] - pa["x"], pb["y"] - pa["y"]]) - rel_true)) < 1.2
    heading_b = np.median([p["heading"] for p in bb if 0.5 < p["t"] < 2.5])
    assert math.degrees(abs(heading_b)) < 12  # eastbound
    assert rec.report["focal_source"] == "homography"


def test_tap_picks_the_tapped_track_and_errors_when_empty():
    objs = [
        DetObject(track=1, cls="car", bbox=(0, 0, 100, 100), conf=0.9),
        DetObject(track=2, cls="truck", bbox=(200, 0, 300, 100), conf=0.9),
    ]
    dets = Detections(
        evidence_sha256="0" * 64,
        fps=10,
        width=640,
        height=360,
        model="x",
        frames=[DetFrame(i=0, t=0.0, objects=objs)],
        tracks=[TrackSummary(track=t, cls="car", first=0, last=0, n=5, mean_conf=0.9) for t in (1, 2)],
    )
    assert rc.pick_other_track(dets, (0, 250.0, 50.0), 0) == 2
    assert rc.pick_other_track(dets, (0, 150.0, 50.0), 0) in (1, 2)  # nearest centre
    empty = Detections(evidence_sha256="0" * 64, fps=10, width=640, height=360, model="x", frames=[], tracks=[])
    with pytest.raises(rc.ReconstructionError):
        rc.pick_other_track(empty, None, 0)


def test_classify_impact():
    assert rc.classify_impact(math.pi / 2, 0.0, np.array([0, 0]), np.array([0.5, 3.0]))[0] == "angle"
    kind, contact = rc.classify_impact(math.pi / 2, math.pi / 2, np.array([0, 0]), np.array([0, 5.0]))
    assert kind == "rear_end" and contact == {"A": "front", "B": "rear"}


def test_snap_corners_moves_a_sloppy_click_onto_the_dash_edge():
    import cv2

    img = np.full((360, 640), 60, np.uint8)
    cv2.rectangle(img, (300, 150), (305, 200), 230, -1)  # a dash: x 300-305, near (bottom) edge at row 200
    ((u, v),) = rc.snap_corners(img, [(298.0, 197.0)])[0]  # a click on the dash, a few px off its corner
    assert u == pytest.approx(302.5, abs=0.6)  # centre of the paint
    assert v == pytest.approx(200.5, abs=0.8)  # the dash's near edge
    # nothing to snap to (plain road): the click stays where it was
    plain = np.full((360, 640), 60, np.uint8)
    pts, moved = rc.snap_corners(plain, [(298.0, 197.0)])
    assert moved == 0 and pts[0] == (298.0, 197.0)


def test_front_to_rear_contact_is_rear_end_even_when_skewed():
    kind, contact = rc.classify_impact(math.radians(85), math.radians(110), np.array([0, 0]), np.array([0.3, 5.0]))
    assert kind == "rear_end" and contact == {"A": "front", "B": "rear"}


def test_vectorised_box_projection_matches_the_loop(monkeypatch):
    """(e) CRASHLENS_VEC_PROJ=1 projects all boxes in one call; the measurements are the same as the per-box loop."""
    import numpy as np

    from crashlens.pipeline import reconstruct as rc
    from crashlens.schemas import DetObject

    H = rc.homography([[400, 600], [880, 600], [760, 420], [520, 420]], 3.66, 12.19)
    cam = rc.solve_camera(H, 1280, 720)
    boxes = {
        i: DetObject(track=1, cls="car", bbox=(500 + 3 * i, 400 + i, 620 + 3 * i, 470 + 2 * i), conf=0.9)
        for i in range(0, 40)
    }
    poses = np.c_[np.zeros(40), np.arange(40) * 1.2, np.full(40, np.pi / 2)]
    runs = []
    for flag in ("0", "1"):
        monkeypatch.setenv("CRASHLENS_VEC_PROJ", flag)
        runs.append(rc.measure_other(boxes, cam, poses, 40, (4.5, 1.8), None, 35))
    (z0, s0), (z1, s1) = runs
    assert [v is None for v in z0] == [v is None for v in z1] and sum(v is not None for v in z0) > 20
    assert all(np.allclose(a, b, atol=1e-9) for a, b in zip(z0, z1) if a is not None)
    assert np.allclose(s0, s1, atol=1e-12)


def test_scaled_camera_maps_the_same_road():
    """(f) A camera rescaled for a downsampled image projects the corresponding pixel to the same road point."""
    import numpy as np

    from crashlens.pipeline import reconstruct as rc

    cam = rc.solve_camera(rc.homography([[400, 600], [880, 600], [760, 420], [520, 420]], 3.66, 12.19), 1280, 720)
    half = rc.scaled_camera(cam, 0.5)
    pts = np.array([[640.0, 650.0], [500.0, 480.0], [900.0, 560.0]])
    e_full, v_full = cam.pix_to_ego(pts)
    e_half, v_half = half.pix_to_ego(pts * 0.5)
    assert np.allclose(e_full, e_half, atol=1e-9) and (v_full == v_half).all()
    assert (half.width, half.height) == (640, 360)


# ---------------------------------------------------------------- integrator robustness (Section 2: zero latching)
def _fwd_steps(speeds_ms, fps, zero_mask=None, rng=None, noise=0.08):
    """EgoSteps reading forward motion `speeds_ms` (m/s), with multiplicative noise and readings forced to 0 where
    zero_mask is set (what the line-scan reported on the real bridge clip)."""
    rng = rng or np.random.default_rng(0)
    out = []
    for i, v in enumerate(speeds_ms):
        r = v * (1 + noise * rng.standard_normal())
        if zero_mask is not None and zero_mask[i]:
            r = 0.0
        out.append(rc.EgoStep(d=np.array([0.0, r / fps]), dtheta=0.0, ok=True, inliers=50))
    return out


def _speed_mph(poses, fps):
    return np.linalg.norm(np.diff(poses[:, :2], axis=0), axis=1) * fps * 2.23694


@pytest.mark.parametrize("pattern", ["scattered", "runs"])
def test_integrator_does_not_latch_onto_zero_readings(pattern):
    fps, n, v = 30, 210, 30 / 2.23694  # 7 s at 30 mph
    rng = np.random.default_rng(3)
    if pattern == "scattered":
        zeros = rng.random(n) < 0.27
    else:  # runs of 4-10 zero readings, 27 % of the clip in total (as on the bridge clip)
        zeros = np.zeros(n, bool)
        while zeros.mean() < 0.27:
            k = int(rng.integers(0, n - 10))
            zeros[k : k + int(rng.integers(4, 11))] = True
    poses, good = rc.integrate_ego(_fwd_steps([v] * n, fps, zeros, rng), fps)
    sp = _speed_mph(poses, fps)
    assert np.median(sp) == pytest.approx(30, rel=0.08)
    assert np.percentile(sp, 10) > 24  # no stretch of the clip collapses toward zero
    assert good <= int((~zeros).sum()) + 5  # the zero readings don't count as measured


def test_integrator_follows_genuine_hard_braking_to_a_stop():
    fps = 30
    v0, a = 13.4, 8.0  # 30 mph, braking at ~0.8 g
    speeds = [v0] * 60 + [max(0.0, v0 - a * k / fps) for k in range(1, 70)] + [0.0] * 60
    poses, _ = rc.integrate_ego(_fwd_steps(speeds, fps, noise=0.03), fps)
    sp = _speed_mph(poses, fps)
    assert np.median(sp[:50]) == pytest.approx(30, rel=0.05)
    assert np.median(sp[-40:]) < 1.0  # it really stops
    dist_true = sum(speeds) / fps
    assert float(np.hypot(*(poses[-1, :2] - poses[0, :2]))) == pytest.approx(dist_true, rel=0.05)


def test_integrator_reports_a_stopped_car_as_stopped():
    poses, _ = rc.integrate_ego(_fwd_steps([0.0] * 90, 30, noise=0.0), 30)
    assert _speed_mph(poses, 30).max() < 0.5


# ---------------------------------------------------------------- line-scan: image-fixed structure is not a stop
def _dashed_road() -> np.ndarray:
    """Plain asphalt with dashed lane lines at x = 0 and x = LANE (3.05 m dash, 9.14 m gap)."""
    from synth_road import PX_PER_M, TEX_X, TEX_Y

    w, h = int((TEX_X[1] - TEX_X[0]) * PX_PER_M), int((TEX_Y[1] - TEX_Y[0]) * PX_PER_M)
    rng = np.random.default_rng(1)
    tex = np.clip(rng.normal(95, 6, (h, w)), 0, 255).astype(np.uint8)
    for x in (0.0, LANE):
        c0 = int((x - TEX_X[0]) * PX_PER_M) - 2
        for y0 in np.arange(TEX_Y[0], TEX_Y[1], 3.05 + 9.14):
            r1, r0 = int((TEX_Y[1] - y0) * PX_PER_M), int((TEX_Y[1] - y0 - 3.05) * PX_PER_M)
            tex[max(0, r0) : max(0, r1), c0 : c0 + 4] = 230
    import cv2 as cv

    return cv.cvtColor(tex, cv.COLOR_GRAY2BGR)


def _line_scan_case(speed, n=60, flicker=None, duplicate=()):
    import cv2 as cv

    cam, tex = Cam(), _dashed_road()
    poses = _drive(n, speed, fps=30) if speed > 0 else [(LANE / 2, 0.0, math.pi / 2)] * n
    # rectangle starting 4 m ahead: where a user clicks the nearest lane corners, just above the hood
    c = rc.solve_camera(rc.homography(lane_rect_clicks(cam, poses[0], y0=4.0), LANE, CYCLE), cam.w, cam.h_px)
    grays = [cv.cvtColor(cam.render(p, tex), cv.COLOR_BGR2GRAY) for p in poses]
    if flicker is not None:  # image-fixed block pattern (compression blocks / exposure) for a few frames, far away
        rows, cols = flicker
        y = np.arange(cam.h_px)[:, None] // 6 + np.arange(cam.w)[None, :] // 6
        blocks = np.where(y % 2 == 0, 60, -60)
        for k in rows:
            g = grays[k].astype(np.int32)
            g[cols[0] : cols[1], :] += blocks[cols[0] : cols[1], :]
            grays[k] = np.clip(g, 0, 255).astype(np.uint8)
    for k in duplicate:  # a re-encode that repeats a frame (the bridge clip has 4 in 207)
        grays[k + 1] = grays[k].copy()
    return rc.line_scan_speeds(grays, c, LANE, None, fps=30)


def test_line_scan_never_reads_image_fixed_structure_as_a_stop():
    v = 13.4 / 30  # 30 mph, metres per frame
    cam = Cam()
    sp, conf = _line_scan_case(13.4, flicker=(range(20, 32), (int(cam.h_px * 0.52), int(cam.h_px * 0.62))))
    false_stops = [(i, round(s, 3), round(c, 2)) for i, (s, c) in enumerate(zip(sp, conf)) if c >= 0.5 and s < 0.1]
    assert not false_stops, false_stops
    ok = conf >= 0.5
    # measured at the 1 px/m resolution floor: 33/59 frames confident (the pattern frames and their neighbours drop
    # out, unmeasured rather than wrong), median 0.2 % off
    assert ok.sum() >= 0.5 * len(sp)
    assert float(np.median(sp[ok])) == pytest.approx(v, rel=0.05)


def test_line_scan_reads_speed_on_clean_paint():
    sp, conf = _line_scan_case(13.4)
    ok = conf >= 0.5
    assert ok.sum() >= 0.8 * len(sp)  # measured 51/59 on this low-resolution test camera (960 px at 100 deg)
    assert float(np.median(sp[ok])) == pytest.approx(13.4 / 30, rel=0.05)


def test_line_scan_does_not_invent_motion_for_a_stopped_car():
    sp, conf = _line_scan_case(0.0)
    assert not [s for s, c in zip(sp, conf) if c >= 0.5 and s > 0.1]


def test_line_scan_leaves_a_repeated_frame_unmeasured_instead_of_reading_a_stop():
    sp, conf = _line_scan_case(13.4, duplicate=(15, 40))
    assert conf[15] < 0.5 and conf[40] < 0.5


# ---------------------------------------------------------------- feature windows: the hood is not the road
def _window_case(speed, tex, n=7, hood_px=0, fps=30):
    """n consecutive frames at `speed` m/s; optionally the bottom `hood_px` rows are an image-fixed, textured band
    (hood, mirrors, a composite's panel edge) that rides with the camera."""
    import cv2 as cv

    cam = Cam()
    poses = _drive(n, speed, fps=fps) if speed > 0 else [(LANE / 2, 0.0, math.pi / 2)] * n
    c = rc.solve_camera(rc.homography(lane_rect_clicks(cam, poses[0], y0=4.0), LANE, CYCLE), cam.w, cam.h_px)
    frames = [cv.cvtColor(cam.render(p, tex), cv.COLOR_BGR2GRAY) for p in poses]
    if hood_px:
        band = np.random.default_rng(5).integers(0, 255, (hood_px, cam.w), dtype=np.uint8)
        band = cv.GaussianBlur(band, (0, 0), 1.5)
        jit = np.random.default_rng(6)
        for f in frames:  # vibration / compression: the band jitters by up to 2 px but goes nowhere
            dx, dy = (int(v) for v in jit.integers(-2, 3, 2))
            f[-hood_px:] = np.roll(np.roll(band, dx, axis=1), dy, axis=0)
    return c, frames


def _stripes() -> np.ndarray:
    """Evenly spaced dark bands across the road every 1.2 m (truss shadows), faint asphalt texture."""
    from synth_road import PX_PER_M, TEX_X, TEX_Y

    w, h = int((TEX_X[1] - TEX_X[0]) * PX_PER_M), int((TEX_Y[1] - TEX_Y[0]) * PX_PER_M)
    rng = np.random.default_rng(2)
    tex = np.clip(rng.normal(120, 4, (h, w)), 0, 255)
    rows = np.arange(h)
    tex[((rows / PX_PER_M) % 1.2) < 0.45, :] -= 55
    import cv2 as cv

    return cv.cvtColor(tex.astype(np.uint8), cv.COLOR_GRAY2BGR)


def test_feature_window_ignores_an_image_fixed_hood_band():
    speed = 15.0
    c, frames = _window_case(speed, texture(), hood_px=110)
    st = rc.ego_window_features(frames, c, rc.ground_roi(c))
    true = speed * (len(frames) - 1) / 30
    assert st.ok, "should measure the road, not give up"
    assert st.d[1] == pytest.approx(true, rel=0.10)


def test_feature_window_never_aliases_periodic_shadows_to_a_stop():
    speed = 15.0
    c, frames = _window_case(speed, _stripes(), hood_px=60)
    st = rc.ego_window_features(frames, c, rc.ground_roi(c))
    true = speed * (len(frames) - 1) / 30
    assert (not st.ok) or st.d[1] == pytest.approx(true, rel=0.15), st  # correct or unmeasured, never confidently wrong


def test_feature_window_reports_a_stopped_car_as_stopped():
    c, frames = _window_case(0.0, texture(), hood_px=110)
    st = rc.ego_window_features(frames, c, rc.ground_roi(c))
    assert st.ok and abs(st.d[1]) < 0.05


def test_without_a_tap_b_is_auto_picked_only_when_exactly_one_vehicle_is_plausible(tmp_path):
    cam, a_poses, b, paths, dets = _crossing_case(tmp_path)
    with pytest.raises(rc.TapRequired):  # the only track vanished 1.4 s before impact: not plausible, ask
        rc.pick_other_track(dets, None, 30)

    # two vehicles closing in A's path: ask; one: pick it
    def box(k, x, grow):
        s_ = 20 + grow * k
        return DetObject(
            track=x,
            cls="car",
            bbox=(480 - s_ + 40 * (x - 1), 300 - s_ / 2, 480 + s_ + 40 * (x - 1), 300 + s_),
            conf=0.9,
        )

    frames = [DetFrame(i=k, t=k / 10, objects=[box(k, 1, 6), box(k, 2, 5)]) for k in range(20)]
    tracks = [TrackSummary(track=t, cls="car", first=0, last=19, n=20, mean_conf=0.9) for t in (1, 2)]
    two = Detections(evidence_sha256="0" * 64, fps=10, width=960, height=540, model="s", frames=frames, tracks=tracks)
    with pytest.raises(rc.TapRequired, match="#1, #2|#2, #1"):
        rc.pick_other_track(two, None, 19)
    one = two.model_copy(
        update={"frames": [f.model_copy(update={"objects": f.objects[:1]}) for f in frames], "tracks": tracks[:1]}
    )
    assert rc.pick_other_track(one, None, 19) == 1


def test_a_track_that_changes_id_and_class_mid_clip_is_one_vehicle():
    def o(track, cls, x):
        return DetObject(track=track, cls=cls, bbox=(x, 200, x + 60, 260), conf=0.9)

    frames = [
        DetFrame(i=k, t=k / 10, objects=[o(16 if k < 10 else 40, "car" if k < 10 else "truck", 300 + 3 * k)])
        for k in range(20)
    ]
    tracks = [
        TrackSummary(track=16, cls="car", first=0, last=9, n=10, mean_conf=0.9),
        TrackSummary(track=40, cls="truck", first=10, last=19, n=10, mean_conf=0.9),
    ]
    d = rc.merge_fragments(
        Detections(evidence_sha256="0" * 64, fps=10, width=960, height=540, model="s", frames=frames, tracks=tracks)
    )
    assert {o_.track for f in d.frames for o_ in f.objects} == {16} and [t.track for t in d.tracks] == [16]
    assert d.tracks[0].first == 0 and d.tracks[0].last == 19 and d.tracks[0].n == 20


# ---------------------------------------------------------------- camera height priors by vehicle type (decision 3)
def _cam_at(height: float):
    cam = Cam(h=height, pitch_deg=4.0)
    pose = (LANE / 2, 0.0, math.pi / 2)
    return rc.homography(lane_rect_clicks(cam, pose, y0=6.0), LANE, CYCLE), cam


def test_a_high_cab_camera_is_accepted_for_a_semi_but_not_for_a_car():
    H, cam = _cam_at(3.4)
    car = rc.solve_camera(H, cam.w, cam.h_px, height_range=rc.CAMERA_HEIGHT["car"][:2])
    semi = rc.solve_camera(H, cam.w, cam.h_px, height_range=rc.CAMERA_HEIGHT["semi"][:2])
    assert car.focal_source == "assumed"
    assert semi.focal_source == "homography" and semi.cam_height == pytest.approx(3.4, abs=0.05)
    assert not semi.height_edge


def test_a_height_near_the_edge_of_the_prior_is_flagged():
    H, cam = _cam_at(3.9)
    semi = rc.solve_camera(H, cam.w, cam.h_px, height_range=rc.CAMERA_HEIGHT["semi"][:2], vehicle="semi")
    assert semi.focal_source == "homography" and semi.height_edge
    assert any("close to the limit" in w for w in semi.warnings)


def test_footprints_far_apart_at_the_confirmed_impact_are_a_reconstruction_failure():
    assert rc.impact_consistency(0.0) == (0.0, None)
    pen, msg = rc.impact_consistency(1.5)
    assert pen == 0.1 and "1.5 m" in msg
    pen, msg = rc.impact_consistency(15.2)
    assert pen == 0.25 and "positions are wrong" in msg and "15.2 m" in msg and "closest approach" not in msg


# ---------------------------------------------------------------- 2.1 coordinate conventions end to end
def _side_case(tmp_path, b_x: float, b_heading: float, b_y0: float, b_speed: float, **kw):
    """A northbound in its lane (x = LANE/2) at 14 m/s; B at lateral b_x, heading b_heading, moving at b_speed
    from b_y0. Exact frames from the synthetic road, B's boxes from the same camera."""
    cam, tex = Cam(), texture()
    n, fps = 30, 10
    a_poses = _drive(n, 14.0)
    b = [(b_x, b_y0 + b_speed * math.sin(b_heading) * k / fps, b_heading) for k in range(n)]
    paths = write_frames(tmp_path, cam, a_poses, tex)
    frames = []
    for k in range(n):
        bx, by, bh = b[k]
        objs = []
        if by - a_poses[k][1] > 6:
            x1, y1, x2, y2 = cam.bbox(a_poses[k], bx, by, bh)
            if x1 > 2 and x2 < cam.w - 3 and y2 < cam.h_px - 3:
                objs.append(DetObject(track=7, cls="car", bbox=(x1, y1, x2, y2), conf=0.9))
        frames.append(DetFrame(i=k, t=k / fps, objects=objs))
    seen = [f.i for f in frames if f.objects]
    dets = Detections(
        evidence_sha256="0" * 64,
        fps=fps,
        width=cam.w,
        height=cam.h_px,
        model="synthetic",
        frames=frames,
        tracks=[TrackSummary(track=7, cls="car", first=seen[0], last=seen[-1], n=len(seen), mean_conf=0.9)],
    )
    box = next(o.bbox for o in dets.frames[seen[0]].objects)
    rec = rc.reconstruct(
        case_id="t",
        sha="0" * 64,
        location_type="multilane_road",
        fps=fps,
        clip_start_s=0.0,
        impact_t_clip=2.8,
        frame_paths=paths,
        dets=dets,
        points=lane_rect_clicks(cam, a_poses[0]),
        width_m=LANE,
        length_m=CYCLE,
        tap=(seen[0], (box[0] + box[2]) / 2, (box[1] + box[3]) / 2),
        left_line="centre",
        **kw,
    )
    return rec, seen


def test_the_camera_vehicles_type_sets_its_size_in_the_scene(tmp_path):
    rec, _ = _side_case(
        tmp_path, b_x=-LANE / 2, b_heading=-math.pi / 2, b_y0=70.0, b_speed=10.0, vehicle_type="semi_trailer"
    )
    a = rec.scene["vehicles"][0]
    assert a["type"] == "semi_trailer" and a["size"] == [21.0, 2.59]
    legacy, _ = _side_case(tmp_path, b_x=-LANE / 2, b_heading=-math.pi / 2, b_y0=70.0, b_speed=10.0, vehicle_type="car")
    assert legacy.scene["vehicles"][0]["type"] == "compact_sedan" and legacy.scene["vehicles"][0]["size"] == [4.5, 1.8]


def test_b_type_confirmed_by_the_user_overrides_the_suggestion_and_the_source_is_recorded(tmp_path):
    rec, _ = _side_case(
        tmp_path,
        b_x=-LANE / 2,
        b_heading=-math.pi / 2,
        b_y0=70.0,
        b_speed=10.0,
        other_type="bus",
        other_type_source="user",
    )
    b = rec.scene["vehicles"][1]
    assert b["type"] == "bus" and b["size"] == [12.2, 2.59]
    assert rec.report["other_type"]["id"] == "bus" and rec.report["other_type"]["source"] == "user"
    # not confirmed: suggested from the class and B's measured height over its frames (synthetic boxes: 1.5 m tall)
    sug, _ = _side_case(
        tmp_path,
        b_x=-LANE / 2,
        b_heading=-math.pi / 2,
        b_y0=70.0,
        b_speed=10.0,
        other_type="bus",
        other_type_source="suggested",
    )
    o = sug.report["other_type"]
    assert o["source"] == "suggested" and o["id"] == "compact_sedan" and "'car'" in o["why"]
    assert o["height_m"] == pytest.approx(1.5, abs=0.25) and o["boxes"] >= 5
    assert sug.scene["vehicles"][1]["type"] == "compact_sedan"


def _rel(rec, k):
    a, b = rec.scene["vehicles"][0]["track"], rec.scene["vehicles"][1]["track"]
    pa = next(p for p in a if abs(p["t"] - k / 10) < 1e-6)
    pb = next(p for p in b if abs(p["t"] - k / 10) < 1e-6)
    return pb["x"] - pa["x"], pb["y"] - pa["y"], pb["heading"], pa


def test_an_oncoming_vehicle_in_the_left_lane_stays_on_the_left_heading_toward_us(tmp_path):
    rec, seen = _side_case(tmp_path, b_x=-LANE / 2, b_heading=-math.pi / 2, b_y0=70.0, b_speed=10.0)
    k = seen[len(seen) // 2]
    dx, dy, bh, pa = _rel(rec, k)
    assert dx == pytest.approx(-LANE, abs=1.0), "B must be one lane to A's LEFT (scene x smaller)"
    assert dy > 5, "B ahead of A"
    assert math.cos(bh - (-math.pi / 2)) > math.cos(math.radians(20)), "B heading south, toward A"
    assert math.cos(pa["heading"] - math.pi / 2) > math.cos(math.radians(10)), "A heading north"
    c = rec.scene["road"]["centre_line_x"]
    assert c is not None and pa["x"] - 1.0 > c > pa["x"] - LANE + 0.5, "centre line on A's left, between the lanes"


def test_a_vehicle_ahead_in_the_right_lane_stays_on_the_right_heading_our_way(tmp_path):
    rec, seen = _side_case(tmp_path, b_x=LANE / 2 + LANE, b_heading=math.pi / 2, b_y0=25.0, b_speed=8.0)
    k = seen[len(seen) // 2]
    dx, dy, bh, _ = _rel(rec, k)
    assert dx == pytest.approx(LANE, abs=1.0), "B must be one lane to A's RIGHT (scene x larger)"
    assert dy > 5
    assert math.cos(bh - math.pi / 2) > math.cos(math.radians(20)), "B heading north, our way"


# ---------------------------------------------------------------- 2.5 which calibration corner failed, and why
def test_corner_report_names_the_corner_off_the_paint_and_why():
    gray = np.full((300, 600), 90, np.uint8)
    for x0 in (200, 400):
        gray[:, x0 - 2 : x0 + 3] = 230  # two solid lane lines
    pts = [(201.0, 250.0), (399.0, 250.0), (399.0, 120.0), (230.0, 120.0)]  # far-left clicked 30 px off its line
    rep = rc.corner_report(gray, pts)
    assert [c["snapped"] for c in rep] == [True, True, True, False]
    assert rep[3]["corner"] == "far-left" and "no lane paint within 8 px" in rep[3]["reason"]


def test_quad_problems_catch_order_and_perspective_mistakes():
    good = [(100, 300), (500, 300), (330, 150), (270, 150)]
    assert rc.quad_problems(good) == []
    assert any("lower in the picture" in p for p in rc.quad_problems([(100, 100), (500, 100), (330, 250), (270, 250)]))
    assert any("closer with distance" in p for p in rc.quad_problems([(270, 300), (330, 300), (500, 150), (100, 150)]))
    assert any("left line" in p for p in rc.quad_problems([(500, 300), (100, 300), (270, 150), (330, 150)]))


# ---------------------------------------------------------------- 2.6 lens-angle sensitivity
def test_lens_sensitivity_gives_a_speed_range_only_when_distances_rest_on_the_lens():
    cam = Cam()
    pts = lane_rect_clicks(cam, (LANE / 2, 0.0, math.pi / 2), y0=6.0)
    width_only = rc.lens_sensitivity(pts, LANE, cam.w, cam.h_px, hfov_used=110.0, speed_ms=15.0, length_assumed=True)
    lo, hi = width_only["speed_mph_range"]
    assert lo < 15 * 2.23694 < hi  # the 110 deg answer sits inside the 90-130 deg range
    assert width_only["depends_on_lens"] and width_only["penalty"] > 0
    dashes = rc.lens_sensitivity(pts, LANE, cam.w, cam.h_px, hfov_used=110.0, speed_ms=15.0, length_assumed=False)
    assert not dashes["depends_on_lens"] and dashes["penalty"] == 0 and dashes["speed_mph_range"] is None


def test_corner_report_is_plain_json():
    import json

    gray = np.full((300, 600), 90, np.uint8)
    gray[:, 198:203] = 230
    gray[100:160, 198:203] = 90  # a dash end, so the vertical sub-pixel step runs
    rep = rc.corner_report(gray, [(200.0, 97.0), (400.0, 250.0), (400.0, 120.0), (200.0, 120.0)])
    json.dumps(rep)  # recon.json is written with the standard encoder
    assert all(type(v) is float for c in rep for v in c["at"])


# ---------------------------------------------------------------- P0 E-03: similar-vehicle id swaps
def _crossing_cars(swap_at=None, n=30):
    """Two same-coloured cars cross paths in the image: car 1 moves right, car 2 moves left, they meet at frame 15.
    With swap_at, the tracker's id 7 follows car 1 until swap_at and car 2 afterwards (what ByteTrack does when two
    identical boxes cross)."""
    frames = []
    for k in range(n):
        c1 = 300 + 12 * k  # car 1 centre x
        c2 = 660 - 12 * k  # car 2 centre x
        on_7, on_8 = (c1, c2) if swap_at is None or k < swap_at else (c2, c1)
        objs = [
            DetObject(track=7, cls="car", bbox=(on_7 - 40, 300, on_7 + 40, 360), conf=0.9),
            DetObject(track=8, cls="car", bbox=(on_8 - 40, 300, on_8 + 40, 360), conf=0.9),
        ]
        frames.append(DetFrame(i=k, t=k / 10, objects=objs))
    tracks = [TrackSummary(track=t, cls="car", first=0, last=n - 1, n=n, mean_conf=0.9) for t in (7, 8)]
    return Detections(evidence_sha256="0" * 64, fps=10, width=960, height=540, model="s", frames=frames, tracks=tracks)


def test_an_id_swap_between_two_crossing_cars_is_detected_at_the_swap_frame():
    d = _crossing_cars(swap_at=16)
    sus = rc.swap_suspects(rc.other_boxes(d, 7))
    assert sus == [16]
    assert rc.swap_suspects(rc.other_boxes(_crossing_cars(), 7)) == []  # no swap, no suspicion


def test_a_suspected_swap_near_impact_needs_a_tap_and_a_tap_keeps_only_that_segment():
    d = _crossing_cars(swap_at=16)
    boxes = rc.other_boxes(d, 7)
    with pytest.raises(rc.SwapSuspected) as e:
        rc.resolve_swaps(boxes, rc.swap_suspects(boxes), tap_frame=None, impact_frame=25, fps=10)
    assert e.value.frame == 16 and "frame 16" in str(e.value)
    kept = rc.resolve_swaps(boxes, [16], tap_frame=20, impact_frame=25, fps=10)
    assert min(kept) == 16 and max(kept) == 29  # the segment the user confirmed
    kept = rc.resolve_swaps(boxes, [16], tap_frame=5, impact_frame=25, fps=10)
    assert max(kept) == 15
    far = rc.resolve_swaps(boxes, [2], tap_frame=None, impact_frame=25, fps=10)  # > 2 s before impact: no question
    assert min(far) == 2


def test_a_box_growing_faster_as_a_car_approaches_is_not_a_swap():
    # the left-turn sample's other vehicle in the 9 frames before impact (area ratio climbs to 2.2 per frame)
    raw = [
        (545, 336, 594, 376),
        (538, 335, 594, 381),
        (530, 333, 596, 385),
        (518, 330, 599, 391),
        (504, 328, 607, 401),
        (486, 324, 620, 414),
        (459, 317, 645, 436),
        (416, 305, 697, 478),
    ]
    boxes = {k: DetObject(track=5, cls="car", bbox=b, conf=0.9) for k, b in enumerate(raw)}
    assert rc.swap_suspects(boxes) == []


def test_box_jumps_after_the_impact_are_not_treated_as_swaps():
    d = _crossing_cars()  # no swap before impact ...
    boxes = rc.other_boxes(d, 7)
    kept = rc.resolve_swaps(boxes, [27], tap_frame=None, impact_frame=25, fps=10)  # ... a jump after it
    assert min(kept) == 0 and 25 in kept


# ---------------------------------------------------------------- P0 F-03: brake lights and red cars are not signals
def test_taillights_and_a_red_car_never_read_as_a_red_light():
    frames = []
    for k in range(30):
        objs = [
            DetObject(track=1, cls="traffic_light", bbox=(470, 60, 486, 100), conf=0.8, state="green"),  # the real head
            DetObject(track=2, cls="car", bbox=(420, 250, 540, 330), conf=0.9),  # car ahead, braking
            DetObject(track=3, cls="traffic_light", bbox=(428, 280, 440, 290), conf=0.6, state="red"),  # its taillight
            DetObject(
                track=4, cls="traffic_light", bbox=(522, 280, 534, 290), conf=0.6, state="red"
            ),  # other taillight
            DetObject(track=5, cls="car", bbox=(455, 180, 505, 215), conf=0.9),  # a red car further on
            DetObject(
                track=6, cls="traffic_light", bbox=(458, 182, 502, 213), conf=0.5, state="red"
            ),  # read as a light
        ]
        frames.append(DetFrame(i=k, t=k / 10, objects=objs))
    dets = Detections(
        evidence_sha256="0" * 64,
        fps=10,
        width=960,
        height=540,
        model="s",
        frames=frames,
        tracks=[TrackSummary(track=t, cls="car", first=0, last=29, n=30, mean_conf=0.9) for t in (2, 5)],
    )
    states = rc.signal_timeline(dets)  # no camera model: the fallback filters
    assert "red" not in states and "green" in states


# ---------------------------------------------------------------- P0 J-06: three or more vehicles
def test_a_third_vehicle_in_near_contact_at_the_impact_is_flagged():
    b = [(0.5, 6.0), (0.4, 5.0), (0.3, 4.0)]  # B (ego metres: x right, y ahead) closing on A
    assert rc.near_contact_vehicles({9: [(1.6, 4.5), (1.5, 3.8), (1.4, 3.6)]}, b) == [9]  # beside B, touching
    assert rc.near_contact_vehicles({9: [(0.2, 2.6), (0.1, 2.2), (0.0, 1.8)]}, b) == [9]  # right in front of A
    assert rc.near_contact_vehicles({9: [(5.2, 6.0), (5.2, 5.0), (5.2, 4.0)]}, b) == []  # a lane over: not involved
    assert rc.near_contact_vehicles({9: [(0.3, 25.0), (0.3, 24.0), (0.3, 23.0)]}, b) == []  # far ahead


# ---------------------------------------------------------------- T-01 / T-02: never invent motion and present it as
# measured
def _late_case(tmp_path, first_seen: int = 0, gap: tuple[int, int] | None = None):
    """Oncoming B in the left lane (straight, no lateral motion); boxes only from frame first_seen on, and none in
    `gap` (a mid-track occlusion)."""
    rec, seen = None, None
    cam, tex = Cam(), texture()
    n, fps = 30, 10
    a_poses = _drive(n, 14.0)
    b = [(-LANE / 2, 70.0 - 10.0 * k / fps, -math.pi / 2) for k in range(n)]
    paths = write_frames(tmp_path, cam, a_poses, tex)
    frames = []
    for k in range(n):
        objs = []
        hidden = k < first_seen or (gap is not None and gap[0] <= k < gap[1])
        if not hidden and b[k][1] - a_poses[k][1] > 6:
            x1, y1, x2, y2 = cam.bbox(a_poses[k], *b[k])
            if x1 > 2 and x2 < cam.w - 3 and y2 < cam.h_px - 3:
                objs.append(DetObject(track=7, cls="car", bbox=(x1, y1, x2, y2), conf=0.9))
        frames.append(DetFrame(i=k, t=k / fps, objects=objs))
    seen = [f.i for f in frames if f.objects]
    dets = Detections(
        evidence_sha256="0" * 64,
        fps=fps,
        width=cam.w,
        height=cam.h_px,
        model="s",
        frames=frames,
        tracks=[TrackSummary(track=7, cls="car", first=seen[0], last=seen[-1], n=len(seen), mean_conf=0.9)],
    )
    box = next(o.bbox for o in dets.frames[seen[0]].objects)
    rec = rc.reconstruct(
        case_id="t",
        sha="0" * 64,
        location_type="multilane_road",
        fps=fps,
        clip_start_s=0.0,
        impact_t_clip=2.8,
        frame_paths=paths,
        dets=dets,
        points=lane_rect_clicks(cam, a_poses[0]),
        width_m=LANE,
        length_m=CYCLE,
        tap=(seen[0], (box[0] + box[2]) / 2, (box[1] + box[3]) / 2),
        left_line="centre",
    )
    return rec, seen


def test_a_late_vehicle_is_not_drawn_moving_sideways_before_it_is_seen(tmp_path):
    rec, seen = _late_case(tmp_path, first_seen=14)
    b = rec.scene["vehicles"][1]["track"]
    t_first = seen[0] / 10
    before = [p for p in b if p["t"] < t_first - 1e-6]
    first = next(p for p in b if abs(p["t"] - t_first) < 1e-6)
    assert before and all(p["kind"] == "assumed" for p in before)
    assert max(abs(p["x"] - first["x"]) for p in before) < 0.05  # lane-following prior: no diagonal
    assert all(math.cos(abs(p["heading"]) - math.pi / 2) > 0.99 for p in before)  # heading along the road
    assert first["kind"] == "measured"


def test_a_mid_track_gap_stays_between_its_measurements_and_is_typed(tmp_path):
    rec, seen = _late_case(tmp_path, gap=(10, 19))
    b = rec.scene["vehicles"][1]["track"]
    lo = next(p for p in b if abs(p["t"] - 0.9) < 1e-6)
    hi = next(p for p in b if abs(p["t"] - 1.9) < 1e-6)
    inside = [p for p in b if 0.95 < p["t"] < 1.85]
    assert all(p["kind"] == "assumed" for p in inside)  # 0.9 s gap: longer than 0.3 s
    xs = [p["x"] for p in inside]
    assert min(lo["x"], hi["x"]) - 0.3 <= min(xs) and max(xs) <= max(lo["x"], hi["x"]) + 0.3  # no overshoot / diagonal


def test_trajectories_are_not_warped_to_make_footprints_touch(tmp_path):
    rec, seen = _late_case(tmp_path)  # B passes in the other lane: the footprints never touch
    assert rec.report["impact_gap_m"] > 1.0
    b = rec.scene["vehicles"][1]["track"]
    last = max(seen[-1], 0) / 10
    p0 = next(p for p in b if abs(p["t"] - last) < 1e-6)
    assert p0["x"] == pytest.approx(-LANE + rec.scene["vehicles"][0]["track"][0]["x"], abs=1.2)  # still one lane left


def test_sample_kinds_interpolate_short_gaps_and_the_last_moments_before_contact_only():
    m = [False] * 3 + [True] * 4 + [False] * 2 + [True] * 3 + [False] * 5 + [True] * 3 + [False] * 2 + [False] * 3
    k = rc.sample_kinds(m, 10, contact=22)
    assert k[:3] == ["assumed"] * 3  # before the first measurement
    assert k[7:9] == ["interpolated"] * 2  # 0.2 s gap
    assert k[12:17] == ["assumed"] * 5  # 0.5 s gap
    assert k[20:22] == ["interpolated"] * 2 and k[22:] == ["assumed"] * 3  # 0.2 s before contact; contact and after


def test_readings_after_the_crash_do_not_hide_the_gap_before_contact():
    m = [True] * 8 + [False, False] + [False] + [True] * 5  # measured again after the contact at frame 10
    k = rc.sample_kinds(m, 10, contact=10)
    assert k[8:10] == ["interpolated", "interpolated"] and k[10] == "assumed"


def test_lane_prior_follows_the_road_the_vehicle_was_measured_on():
    import numpy as np

    t = np.arange(10) / 10
    # cross traffic: measured from frame 5 moving +x at 12 m/s, 2 m/s of drift in y
    xy = np.zeros((10, 2))
    v = np.zeros((10, 2))
    hd = np.zeros(10)
    xy[5:, 0] = -30 + 12 * (t[5:] - 0.5)
    xy[5:, 1] = 3.0
    v[5:] = [12.0, 2.0]
    xy2, v2, hd2 = rc.lane_prior(xy, v, hd, t, 5, [True] * 10)
    assert np.allclose(xy2[:5, 1], 3.0)  # lateral position held
    assert np.allclose(xy2[:5, 0], -30 - 12 * (0.5 - t[:5]))  # along its own road, at its measured speed
    assert np.allclose(hd2[:5], 0.0) and np.allclose(v2[:5], [12.0, 0.0])
    # oncoming traffic on the camera car's road: along y, heading -pi/2
    xy = np.zeros((10, 2))
    v = np.zeros((10, 2))
    hd = np.zeros(10)
    xy[5:, 0] = -1.8
    xy[5:, 1] = 60 - 15 * (t[5:] - 0.5)
    v[5:] = [3.0, -15.0]
    xy2, v2, hd2 = rc.lane_prior(xy, v, hd, t, 5, [True] * 10)
    assert np.allclose(xy2[:5, 0], -1.8) and np.allclose(hd2[:5], -np.pi / 2)


def test_focal_fallback_uses_the_lens_angle_the_calibration_was_made_with():
    """When the focal length can't be taken from the corners (implausible height), the fallback lens is the one the
    calibration assumed (the user's lens angle or camera type), not a fixed 110 degrees."""
    import math

    from crashlens.pipeline import reconstruct as rc

    pts = [[400, 600], [880, 600], [760, 420], [520, 420]]
    H = rc.homography(pts, 3.66, 12.19)
    narrow = rc.solve_camera(H, 1280, 720, height_range=(0.1, 0.2), fallback_hfov_deg=80.0)
    assert narrow.focal_source == "assumed"
    assert narrow.f == pytest.approx(640 / math.tan(math.radians(40.0)))
    default = rc.solve_camera(H, 1280, 720, height_range=(0.1, 0.2))
    assert default.f == pytest.approx(640 / math.tan(math.radians(rc.DEFAULT_HFOV_DEG / 2)))
    assert any("80°" in w for w in narrow.warnings)


def _scene(kind: str):
    """A 200x400 grey road with one vertical marking near x=200: thin paint, a step (curb or road edge), or a wide
    bright band (a sidewalk or a strip of concrete)."""
    import numpy as np

    g = np.full((200, 400), 70.0, np.float32)
    if kind == "paint":
        g[:, 196:204] = 220
    elif kind == "step":
        g[:, 200:] = 200
    elif kind == "band":
        g[:, 170:260] = 210
    return g


def test_snapping_moves_onto_thin_paint_only_never_onto_a_curb_or_road_edge():
    from crashlens.pipeline import reconstruct as rc

    (u, v), moved, why, _ = rc.snap_one(_scene("paint"), 195.0, 100.0)
    assert moved and abs(u - 199.5) < 1.0
    (u, v), moved, why, _ = rc.snap_one(_scene("step"), 197.0, 100.0)
    assert not moved and (u, v) == (197.0, 100.0) and "curb or road edge" in why
    (u, v), moved, why, _ = rc.snap_one(_scene("band"), 197.0, 100.0)  # no contrast at all inside a wide band
    assert not moved and (u, v) == (197.0, 100.0)


def test_corners_off_paint_lower_the_reconstruction_confidence():
    """The low-confidence path: with fewer than 2 of the 4 corners on painted lines (a curb or road edge was used),
    the reconstruction's confidence drops by 0.1."""
    from crashlens.pipeline import reconstruct as rc

    assert [rc.paint_penalty(n) for n in range(5)] == [0.1, 0.1, 0.0, 0.0, 0.0]


def test_lights_seen_after_the_camera_car_turns_away_are_not_credited_to_its_approach():
    """Owner's fix: a light counts for an approach only if it governs it. The camera sees the faces of the lights for
    the approach it is travelling on at that moment; after A turns from N to W, a red seen then belongs to the W
    approach, not A's (N) and not an oncoming B's (S)."""
    import math as m

    heads = [m.pi / 2] * 5 + [m.pi / 2 + m.radians(60)] * 3  # northbound, then turned 60 deg left (now westbound)
    lights = ["green"] * 5 + ["red"] * 3
    sa, sb, seen_b = rc.attribute_lights(lights, heads, "N", "S")
    assert sa == ["green"] * 5 + ["unknown"] * 3
    assert sb == ["green"] * 5 + ["unknown"] * 3  # same axis as A's original approach: same phase
    assert not seen_b
    sa, sb, _ = rc.attribute_lights(lights, heads, "N", "E")  # B is cross traffic: opposite phase, never the W red
    assert sb == ["red"] * 5 + ["unknown"] * 3
    sa, sb, seen_b = rc.attribute_lights(lights, heads, "N", "W")  # B on the approach A turned onto: seen directly
    assert sb == ["red"] * 5 + ["red"] * 3 and seen_b
