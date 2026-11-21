"""Reconstruction (plan Step 3): pixels -> metres -> a replayable scene.json.

The road is flat, so one homography H (from four user clicks on a road rectangle of known size) maps any road
pixel to metres. From H we also recover the camera (focal length, height, where it sits and which way it points),
so we know where the camera car is relative to every projected point.

1. Ego-motion: track road-texture corners between frames (Lucas-Kanade), project both ends through H, and fit a
   rigid 2D motion (RANSAC). Integrating it gives the camera car's own path.
2. The other vehicle: bottom-centre of its box -> road point (its near edge) -> pushed back along the viewing ray
   by its half-depth -> world coordinates via the ego pose at that frame.
3. Kalman (constant velocity) + RTS smoother per vehicle, measurement noise growing with distance squared.
4. Impact = first time the two oriented footprints overlap (shapely). Road = a procedural template aligned to
   the tracks (the plan's 3.7: road geometry is not reconstructed).

Coordinates: world x east, y north (metres), heading = atan2(vy, vx). The camera car starts at the origin
heading north; the whole scene is then shifted onto the road template.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field

import cv2
import numpy as np
from filterpy.kalman import KalmanFilter
from scipy.interpolate import CubicSpline
from shapely.affinity import rotate, translate
from shapely.geometry import box as shp_box

from ..schemas import Detections, DetObject

DEFAULT_HFOV_DEG = 110.0  # typical dashcam (plan: 120-140 diagonal-ish); used when H can't give the focal length
CAM_AHEAD_OF_CENTRE_M = 0.9  # windshield-mounted dashcam sits ~0.9 m ahead of the car's centre
PIXEL_ERR = 1.5  # px: how far a box's bottom edge wobbles
SIZES = {"car": (4.5, 1.8), "truck": (5.8, 2.0), "pickup": (5.8, 2.0), "suv": (4.8, 1.9), "bus": (12.0, 2.6),
         "motorcycle": (2.2, 0.8)}
SCENE_TYPE = {"car": "car", "truck": "pickup", "bus": "bus", "motorcycle": "motorcycle"}
COLORS = {"A": "#3b82f6", "B": "#ef4444"}
TEMPLATES = {"intersection_signal": "intersection_signal_4way", "intersection_stop": "intersection_stop_4way",
             "multilane_road": "straight_multilane", "parking_lot": "parking_aisle"}


class ReconstructionError(ValueError):
    pass


# ------------------------------------------------------------------ calibration geometry
def homography(points: Sequence[Sequence[float]], width_m: float, length_m: float) -> np.ndarray:
    """Image -> road-rectangle metres. Points: near-left, near-right, far-right, far-left."""
    img = np.float32(points)
    if not np.all(np.isfinite(img)):
        raise ReconstructionError("calibration points must be finite numbers")
    quad = img.reshape(-1, 1, 2)
    if not cv2.isContourConvex(quad) or abs(cv2.contourArea(quad)) < 100:
        raise ReconstructionError("the four points must form a convex shape on the road (near-left, near-right, far-right, far-left)")
    road = np.array([[0, 0], [width_m, 0], [width_m, length_m], [0, length_m]], dtype=np.float64)
    return _dlt4(np.asarray(points, dtype=np.float64), road)


def _dlt4(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """Exact 4-point homography in float64 (cv2.getPerspectiveTransform is float32, which is too coarse
    for recovering the focal length from a small, distant rectangle)."""
    A, b = [], []
    for (u, v), (x, y) in zip(src, dst):
        A.append([u, v, 1, 0, 0, 0, -x * u, -x * v])
        A.append([0, 0, 0, u, v, 1, -y * u, -y * v])
        b += [x, y]
    h = np.linalg.solve(np.array(A), np.array(b))
    return np.append(h, 1.0).reshape(3, 3)


def apply_h(H: np.ndarray, pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Project pixels through H. Returns (N,2) metres and a validity mask (the point is below the horizon)."""
    p = np.asarray(pts, dtype=np.float64).reshape(-1, 2)
    hom = np.c_[p, np.ones(len(p))] @ H.T
    w = hom[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        out = hom[:, :2] / w[:, None]
    return out, w


@dataclass
class Camera:
    H: np.ndarray
    width: int
    height: int
    f: float
    focal_source: str
    foot: np.ndarray  # camera's ground point in rectangle metres
    fwd: np.ndarray  # unit vector: optical axis projected on the road
    cam_height: float | None
    w_sign: float  # sign of H's w for road pixels (below the horizon)
    warnings: list[str] = field(default_factory=list)

    @property
    def right(self) -> np.ndarray:
        return np.array([self.fwd[1], -self.fwd[0]])

    def pix_to_ego(self, pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Pixels -> camera-car frame (x right, y forward, metres from the camera's ground point)."""
        g, w = apply_h(self.H, pts)
        rel = g - self.foot
        ego = np.c_[rel @ self.right, rel @ self.fwd]
        valid = (w * self.w_sign > 0) & np.all(np.isfinite(ego), axis=1)
        return ego, valid


def _pose_from_h(H: np.ndarray, f: float, cx: float, cy: float) -> tuple[np.ndarray, np.ndarray] | None:
    """Rotation and camera centre (in rectangle metres, z up) for a given focal length."""
    G = np.linalg.inv(H)  # road -> image
    Kinv = np.array([[1 / f, 0, -cx / f], [0, 1 / f, -cy / f], [0, 0, 1]])
    B = Kinv @ G
    for sgn in (1.0, -1.0):
        lam = sgn * 2 / (np.linalg.norm(B[:, 0]) + np.linalg.norm(B[:, 1]))
        r1, r2, t = lam * B[:, 0], lam * B[:, 1], lam * B[:, 2]
        R = np.c_[r1, r2, np.cross(r1, r2)]
        U, _, Vt = np.linalg.svd(R)
        R = U @ Vt
        if np.linalg.det(R) < 0:
            continue
        C = -R.T @ t
        if C[2] > 0 and t[2] > 0:  # camera above the road, rectangle in front of it
            return R, C
    return None


def solve_camera(H: np.ndarray, width: int, height: int) -> Camera:
    """Recover focal length and camera pose from H (principal point at the image centre)."""
    cx, cy = width / 2, height / 2
    warnings: list[str] = []
    G = np.linalg.inv(H)
    T = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]])
    M = T @ G
    m1, m2 = M[:, 0], M[:, 1]
    cands = []
    den = m1[2] * m2[2]
    if abs(den) > 1e-9 * (abs(m1[0] * m2[0]) + 1):
        f2 = -(m1[0] * m2[0] + m1[1] * m2[1]) / den
        if f2 > 0:
            cands.append(math.sqrt(f2))
    den2 = m1[2] ** 2 - m2[2] ** 2
    if abs(den2) > 1e-15:
        f2 = (m2[0] ** 2 + m2[1] ** 2 - m1[0] ** 2 - m1[1] ** 2) / den2
        if f2 > 0:
            cands.append(math.sqrt(f2))
    f_default = (width / 2) / math.tan(math.radians(DEFAULT_HFOV_DEG) / 2)
    f, source, pose = f_default, "assumed", None
    for fc in cands:
        if 0.2 * width < fc < 3.0 * width:
            p = _pose_from_h(H, fc, cx, cy)
            if p is not None and 0.5 < p[1][2] < 4.0:
                f, source, pose = fc, "homography", p
                break
    if pose is None:
        pose = _pose_from_h(H, f_default, cx, cy)
        warnings.append(f"Focal length could not be measured from the rectangle; assumed a {DEFAULT_HFOV_DEG:.0f}° lens.")
    # Which side of the horizon is road: the bottom-centre pixel is road.
    _, w = apply_h(H, np.array([[cx, height - 1]]))
    w_sign = float(np.sign(w[0])) or 1.0
    if pose is not None:
        R, C = pose
        axis = R.T @ np.array([0.0, 0.0, 1.0])  # optical axis in road coordinates
        fwd = axis[:2] / (np.linalg.norm(axis[:2]) or 1.0)
        foot, cam_h = C[:2].copy(), float(C[2])
        if not 0.6 < cam_h < 3.5:
            warnings.append(f"Recovered camera height {cam_h:.2f} m is implausible; check the four calibration points.")
    else:
        g, _ = apply_h(H, np.array([[cx, height - 1]]))
        fwd, foot, cam_h = np.array([0.0, 1.0]), g[0] - np.array([0.0, 2.5]), None
        warnings.append("Camera pose could not be recovered; using a rough fallback (low confidence).")
    return Camera(H=H, width=width, height=height, f=float(f), focal_source=source, foot=foot, fwd=fwd,
                  cam_height=cam_h, w_sign=w_sign, warnings=warnings)


BEV_RES = 0.05  # metres per bird's-eye pixel
BEV_X = (-7.0, 7.0)  # lateral range (right of the camera)
BEV_Y = (3.0, 30.0)  # range ahead of the camera


@dataclass
class Bev:
    """Bird's-eye remap of the road ahead: frame pixels -> a metric top-down image (row 0 = far edge)."""

    mapx: np.ndarray
    mapy: np.ndarray
    valid: np.ndarray  # uint8 mask of BEV pixels that come from road below the horizon
    x0: float = BEV_X[0]  # ego x of column 0

    def warp(self, img: np.ndarray, nearest: bool = False) -> np.ndarray:
        return cv2.remap(img, self.mapx, self.mapy, cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    def px_to_ego(self) -> np.ndarray:
        return np.array([[BEV_RES, 0, self.x0], [0, -BEV_RES, BEV_Y[1]], [0, 0, 1]])


def lane_lateral_range(cam: Camera, width_m: float, length_m: float, pad: float = 0.3) -> tuple[float, float]:
    """Lateral extent (ego x) of the calibrated lane rectangle: road we know is flat. Curbs, sidewalks and
    verges sit above the road plane and would read as faster motion, so ego-motion only looks inside the lane."""
    corners = np.array([[0, 0], [width_m, 0], [width_m, length_m], [0, length_m]], dtype=float)
    xs = (corners - cam.foot) @ cam.right
    return float(xs.min() - pad), float(xs.max() + pad)


def make_bev(cam: Camera, x_range: tuple[float, float] | None = None) -> Bev:
    x0, x1 = x_range or BEV_X
    cols = int(round((x1 - x0) / BEV_RES))
    rows = int(round((BEV_Y[1] - BEV_Y[0]) / BEV_RES))
    cc, rr = np.meshgrid(np.arange(cols), np.arange(rows))
    ex = x0 + cc * BEV_RES
    ey = BEV_Y[1] - rr * BEV_RES
    ground = cam.foot + ex[..., None] * cam.right + ey[..., None] * cam.fwd  # rectangle metres
    Hinv = np.linalg.inv(cam.H)
    g = np.stack([ground[..., 0], ground[..., 1], np.ones_like(ex)], -1) @ Hinv.T
    with np.errstate(divide="ignore", invalid="ignore"):
        u, v = g[..., 0] / g[..., 2], g[..., 1] / g[..., 2]
    # Only BEV pixels that map back to a road pixel on the right side of the horizon.
    w_road = (np.stack([u, v, np.ones_like(u)], -1) @ cam.H.T)[..., 2] * cam.w_sign
    ok = np.isfinite(u) & np.isfinite(v) & (u >= 0) & (u < cam.width - 1) & (v >= 0) & (v < cam.height - 1) & (w_road > 0)
    u = np.where(ok, u, -1).astype(np.float32)
    v = np.where(ok, v, -1).astype(np.float32)
    return Bev(mapx=u, mapy=v, valid=(ok * 255).astype(np.uint8), x0=x0)


def road_mask(cam: Camera) -> Bev:
    """Kept for callers/tests: the bird's-eye remap used for ego-motion."""
    return make_bev(cam)


# ------------------------------------------------------------------ ego-motion
@dataclass
class EgoStep:
    d: np.ndarray  # translation of the car in the previous frame's ego coords (x right, y forward), metres
    dtheta: float  # yaw change, radians, positive = turning left
    ok: bool
    inliers: int  # here: 100 x ECC correlation (alignment quality)


_FAIL = EgoStep(np.zeros(2), 0.0, False, 0)


def ego_step(g0: np.ndarray, g1: np.ndarray, cam: Camera, bev: Bev, box_mask: np.ndarray | None = None,
             init: np.ndarray | None = None) -> EgoStep:
    """Rigid road motion between two frames: warp both to the bird's-eye view, phase-correlate for the
    translation, refine with ECC (Euclidean), then convert the pixel warp to metres."""
    b0 = bev.warp(g0).astype(np.float32)
    b1 = bev.warp(g1).astype(np.float32)
    m0 = bev.valid.copy()
    if box_mask is not None:
        m0 &= bev.warp(box_mask, nearest=True)
    m0 = cv2.erode(m0, np.ones((5, 5), np.uint8))
    # Forward motion moves road toward the near (bottom) edge: template pixels there have no counterpart in the
    # next frame. Drop the nearest 3 m of the template so only overlapping road drives the fit.
    m0[-int(3.0 / BEV_RES):, :] = 0
    if int(np.count_nonzero(m0)) < 0.1 * m0.size:
        return _FAIL
    # normalise brightness inside the mask so phase correlation sees texture, not exposure
    for b in (b0, b1):
        sel = m0 > 0
        mu, sd = float(b[sel].mean()), float(b[sel].std()) or 1.0
        b -= mu
        b /= sd
        b[~sel] = 0
    if init is None:
        win = cv2.createHanningWindow(b0.shape[::-1], cv2.CV_32F)
        (dx, dy), resp = cv2.phaseCorrelate(b0, b1, win)
        if resp < 0.02:
            return _FAIL
        W = np.array([[1, 0, dx], [0, 1, dy]], np.float32)
    else:
        W = init.astype(np.float32)
    try:
        cc, W = cv2.findTransformECC(b0, b1, W, cv2.MOTION_EUCLIDEAN,
                                     (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 120, 1e-5), m0, 5)
    except cv2.error:
        return _FAIL
    if cc < 0.3:
        return EgoStep(np.zeros(2), 0.0, False, int(100 * cc))
    A = bev.px_to_ego()
    M = A @ np.vstack([W, [0, 0, 1]]) @ np.linalg.inv(A)  # maps ego coords in frame i -> frame i+1
    Rs = M[:2, :2]
    ts = M[:2, 2]
    rot_static = math.atan2(Rs[1, 0], Rs[0, 0])
    # Static points: p1 = Rs p0 + ts = Re^T (p0 - d)  =>  Re = Rs^T, d = -Re ts
    Re = Rs.T
    d = -Re @ ts
    return EgoStep(d=d, dtheta=-rot_static, ok=True, inliers=int(100 * cc))


def _hampel(x: np.ndarray, window: int = 7, k: float = 3.0, floor: float = 0.0) -> np.ndarray:
    out = x.copy()
    half = window // 2
    for i in range(len(x)):
        w = x[max(0, i - half): i + half + 1]
        w = w[np.isfinite(w)]
        if len(w) == 0:
            continue
        med = float(np.median(w))
        mad = 1.4826 * float(np.median(np.abs(w - med)))
        if not np.isfinite(x[i]) or abs(x[i] - med) > k * mad + floor:
            out[i] = med
    return out


def integrate_ego(steps: list[EgoStep], fps: float, skip: set[int] | None = None) -> tuple[np.ndarray, int]:
    """Per-frame camera pose [x, y, psi] (psi = heading of the car's forward axis). Failed or implausible
    steps are replaced by the local median (constant-velocity bridge). Returns poses and the count of good steps."""
    n = len(steps)
    fwd = np.array([s.d[1] if s.ok else np.nan for s in steps])
    lat = np.array([s.d[0] if s.ok else np.nan for s in steps])
    yaw = np.array([s.dtheta if s.ok else np.nan for s in steps])
    for i in skip or ():
        if 0 <= i < n:
            fwd[i] = lat[i] = yaw[i] = np.nan
    ok = int(np.isfinite(fwd).sum())
    if ok == 0:
        raise ReconstructionError("Could not measure the camera car's motion (no road texture tracked between frames).")
    fwd = _hampel(fwd, floor=0.25)
    lat = _hampel(lat, floor=0.08)
    yaw = _hampel(yaw, floor=math.radians(0.8))
    for arr in (fwd, lat, yaw):
        # Gaps hold the last measured motion (constant-velocity bridge). Interpolating instead would blend in the
        # motion *after* the gap, e.g. make the car brake before an impact whose jolt frames were skipped.
        good = np.isfinite(arr)
        first = int(np.argmax(good))
        arr[:first] = arr[first]
        for i in range(first + 1, n):
            if not np.isfinite(arr[i]):
                arr[i] = arr[i - 1]
    poses = np.zeros((n + 1, 3))
    poses[0] = (0.0, 0.0, math.pi / 2)
    for i in range(n):
        x, y, psi = poses[i]
        f_u = np.array([math.cos(psi), math.sin(psi)])
        r_u = np.array([math.sin(psi), -math.cos(psi)])
        dx, dy = lat[i] * r_u + fwd[i] * f_u
        poses[i + 1] = (x + dx, y + dy, psi + yaw[i])
    return poses, ok


def ego_to_world(pose: np.ndarray, ego: np.ndarray) -> np.ndarray:
    x, y, psi = pose
    f_u = np.array([math.cos(psi), math.sin(psi)])
    r_u = np.array([math.sin(psi), -math.cos(psi)])
    e = np.atleast_2d(ego)
    return np.c_[x + e[:, 0] * r_u[0] + e[:, 1] * f_u[0], y + e[:, 0] * r_u[1] + e[:, 1] * f_u[1]]


# ------------------------------------------------------------------ smoothing
def kalman_smooth(t: np.ndarray, z: list[np.ndarray | None], sig: list[float], accel_std: float) -> tuple[np.ndarray, np.ndarray]:
    """Constant-velocity Kalman + RTS over all frames; None = no measurement. Returns states (n,4) and pos sigma (n,)."""
    n = len(t)
    first = next((i for i in range(n) if z[i] is not None), None)
    if first is None:
        raise ReconstructionError("no measurements to smooth")
    dt = float(np.median(np.diff(t))) if n > 1 else 0.1
    kf = KalmanFilter(dim_x=4, dim_z=2)
    kf.F = np.array([[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)
    kf.H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], dtype=float)
    G = np.array([[dt * dt / 2, 0], [0, dt * dt / 2], [dt, 0], [0, dt]])
    kf.Q = G @ G.T * accel_std ** 2
    nxt = next((i for i in range(first + 1, min(n, first + 6)) if z[i] is not None), None)
    v0 = (z[nxt] - z[first]) / (t[nxt] - t[first]) if nxt is not None else np.zeros(2)
    kf.x = np.array([*z[first], *v0], dtype=float)
    kf.P = np.diag([sig[first] ** 2, sig[first] ** 2, 16.0, 16.0])
    mu, cov = [], []
    for i in range(first, n):
        if i > first:
            kf.predict()
        if z[i] is not None:
            kf.update(np.asarray(z[i], dtype=float), R=np.eye(2) * max(sig[i], 0.05) ** 2)
        mu.append(kf.x.copy())
        cov.append(kf.P.copy())
    xs, Ps, _, _ = kf.rts_smoother(np.array(mu), np.array(cov))
    states = np.zeros((n, 4))
    psig = np.zeros(n)
    states[first:] = xs
    psig[first:] = np.sqrt(np.maximum(Ps[:, 0, 0], 0) + np.maximum(Ps[:, 1, 1], 0)) / math.sqrt(2)
    # Before the first sighting: constant-velocity extrapolation backwards with growing uncertainty.
    for i in range(first):
        back = t[first] - t[i]
        states[i] = [*(xs[0, :2] - xs[0, 2:] * back), *xs[0, 2:]]
        psig[i] = psig[first] + 0.6 * back
    return states, psig


def headings(states: np.ndarray, min_speed: float = 0.8) -> np.ndarray:
    v = np.hypot(states[:, 2], states[:, 3])
    h = np.arctan2(states[:, 3], states[:, 2])
    out = h.copy()
    last = None
    for i in range(len(h)):
        if v[i] >= min_speed:
            last = h[i]
        elif last is not None:
            out[i] = last
    first_good = next((h[i] for i in range(len(h)) if v[i] >= min_speed), math.pi / 2)
    for i in range(len(h)):
        if v[i] >= min_speed:
            break
        out[i] = first_good
    return np.unwrap(out)


# ------------------------------------------------------------------ the other vehicle
def pick_other_track(dets: Detections, tap: tuple[int, float, float] | None, impact_frame: int) -> int:
    """The track the user tapped (box containing the tap, else the nearest box centre on that frame);
    without a tap, the vehicle track that is largest in frame around the impact."""
    if not dets.tracks:
        raise ReconstructionError("No other vehicle was detected in the clip.")
    tracked = {t.track for t in dets.tracks}
    if tap is not None:
        fi, u, v = tap
        if not 0 <= fi < len(dets.frames):
            raise ReconstructionError("The tapped frame is outside the clip.")
        boxes = [o for o in dets.frames[fi].objects if o.track in tracked]
        if not boxes:
            raise ReconstructionError("No tracked vehicle on the tapped frame; tap a frame where the other car is boxed.")
        inside = [o for o in boxes if o.bbox[0] <= u <= o.bbox[2] and o.bbox[1] <= v <= o.bbox[3]]
        if inside:
            return min(inside, key=lambda o: (o.bbox[2] - o.bbox[0]) * (o.bbox[3] - o.bbox[1])).track
        return min(boxes, key=lambda o: math.hypot((o.bbox[0] + o.bbox[2]) / 2 - u, (o.bbox[1] + o.bbox[3]) / 2 - v)).track
    score: Counter[int] = Counter()
    for f in dets.frames[max(0, impact_frame - 15): impact_frame + 1]:
        for o in f.objects:
            if o.track in tracked:
                score[o.track] += (o.bbox[2] - o.bbox[0]) * (o.bbox[3] - o.bbox[1])
    if not score:
        return dets.tracks[0].track
    return score.most_common(1)[0][0]


def other_boxes(dets: Detections, track: int) -> dict[int, DetObject]:
    return {f.i: o for f in dets.frames for o in f.objects if o.track == track}


def measure_other(boxes: dict[int, DetObject], cam: Camera, poses: np.ndarray, n: int, size: tuple[float, float],
                  heading_est: np.ndarray | None, impact_frame: int) -> tuple[list[np.ndarray | None], list[float]]:
    """World-position measurements of the other vehicle's centre per frame (None where unusable)."""
    L, W = size
    z: list[np.ndarray | None] = [None] * n
    sig = [5.0] * n
    hcam = cam.cam_height or 1.3
    for i, o in boxes.items():
        if i >= n:
            continue
        x1, y1, x2, y2 = o.bbox
        if y2 >= cam.height - 3 or x1 <= 2 or x2 >= cam.width - 3:
            continue  # box cut off by the frame edge: its bottom isn't the road contact
        ego, valid = cam.pix_to_ego(np.array([[(x1 + x2) / 2, y2]]))
        if not valid[0] or ego[0, 1] < 0.5 or ego[0, 1] > 120:
            continue
        near = ego_to_world(poses[i], ego[0])[0]
        cam_w = ego_to_world(poses[i], np.zeros(2))[0]
        ray = near - cam_w
        dist = float(np.linalg.norm(ray))
        u = ray / (dist or 1.0)
        if heading_est is not None:
            rel = heading_est[i] - math.atan2(u[1], u[0])
            depth = abs(L / 2 * math.cos(rel)) + abs(W / 2 * math.sin(rel))
        else:
            depth = L / 2
        z[i] = near + u * depth
        zf = max(float(ego[0, 1]), 1.0)
        s = 0.15 + PIXEL_ERR * zf * zf / (cam.f * hcam)
        if abs(i - impact_frame) <= 2:
            s *= 3  # camera jolt around the impact
        sig[i] = s
    return z, sig


# ------------------------------------------------------------------ signals
MAST_HEIGHT_M = 5.1  # typical height of a mast-arm signal head


def signal_timeline(dets: Detections, cam: "Camera | None" = None) -> list[str]:
    """Per-frame state of the light that governs the camera car's lane, then a 5-frame majority.

    Cross-street heads are often visible too (and show the opposite colour), so a light only counts if it hangs
    over the camera car's own road: assuming a mast-arm height, its row below the horizon gives its distance,
    and its column then gives its lateral offset. Without a camera model, fall back to lights near the centre."""
    from .perception import majority

    W, Hh = dets.width, dets.height
    out = []
    for f in dets.frames:
        votes: Counter[str] = Counter()
        for o in f.objects:
            if o.cls != "traffic_light" or o.state in (None, "unknown"):
                continue
            x1, y1, x2, y2 = o.bbox
            u, v = (x1 + x2) / 2, (y1 + y2) / 2
            area = max(1.0, (x2 - x1) * (y2 - y1))
            if cam is not None:
                h = cam.H
                den = h[2, 1]
                v_h = -(h[2, 0] * u + h[2, 2]) / den if abs(den) > 1e-12 else Hh * 0.45  # horizon row at column u
                if v >= v_h - 2:
                    continue  # at or below the horizon: not a mast-arm head
                hcam = cam.cam_height or 1.3
                z = cam.f * (MAST_HEIGHT_M - hcam) / (v_h - v)
                lateral = (u - W / 2) * z / cam.f
                if abs(lateral) > 4.5 or z > 120:
                    continue
                votes[o.state] += area * o.conf * math.exp(-((lateral / 2.5) ** 2))
            else:
                if y2 > 0.65 * Hh or abs(u - W / 2) > 0.12 * W:
                    continue
                votes[o.state] += area * o.conf
        out.append(votes.most_common(1)[0][0] if votes else "unknown")
    return majority(out)


def segments(states: list[str], times: Sequence[float]) -> list[dict]:
    segs: list[dict] = []
    for s, t in zip(states, times):
        if not segs or segs[-1]["s"] != s:
            segs.append({"t": round(float(t), 3), "s": s})
    return segs or [{"t": 0.0, "s": "unknown"}]


# ------------------------------------------------------------------ impact + template alignment
def footprint(x: float, y: float, h: float, size: tuple[float, float]):
    L, W = size
    return translate(rotate(shp_box(-L / 2, -W / 2, L / 2, W / 2), h, use_radians=True, origin=(0, 0)), x, y)


def find_impact(t: np.ndarray, a: np.ndarray, ah: np.ndarray, b: np.ndarray, bh: np.ndarray,
                sa: tuple[float, float], sb: tuple[float, float], t_hint: float, window: tuple[float, float] = (1.0, 0.3)
                ) -> tuple[float, float]:
    """First overlap time of the footprints near the confirmed impact (0.01 s steps); else closest approach.
    Returns (time, gap_m at that time; 0 if they touch)."""
    lo, hi = max(t[0], t_hint - window[0]), min(t[-1], t_hint + window[1])
    best = (t_hint, float("inf"))
    for tt in np.arange(lo, hi + 1e-9, 0.01):
        ax, ay = np.interp(tt, t, a[:, 0]), np.interp(tt, t, a[:, 1])
        bx, by = np.interp(tt, t, b[:, 0]), np.interp(tt, t, b[:, 1])
        pa = footprint(ax, ay, float(np.interp(tt, t, ah)), sa)
        pb = footprint(bx, by, float(np.interp(tt, t, bh)), sb)
        if pa.intersects(pb):
            return float(tt), 0.0
        d = pa.distance(pb)
        if d < best[1]:
            best = (float(tt), float(d))
    return best


def classify_impact(ah: float, bh: float, a_xy: np.ndarray, b_xy: np.ndarray) -> tuple[str, dict[str, str]]:
    diff = abs((bh - ah + math.pi) % (2 * math.pi) - math.pi)
    deg = math.degrees(diff)

    def side_of(h: float, here: np.ndarray, there: np.ndarray) -> str:
        rel = math.atan2(there[1] - here[1], there[0] - here[0]) - h
        rel = (rel + math.pi) % (2 * math.pi) - math.pi
        if abs(rel) < math.radians(40):
            return "front"
        if abs(rel) > math.radians(140):
            return "rear"
        return "left_side" if rel > 0 else "right_side"

    ca, cb = side_of(ah, a_xy, b_xy), side_of(bh, b_xy, a_xy)
    if deg < 20:
        kind = "rear_end" if "front" in (ca, cb) and "rear" in (ca, cb) else "sideswipe"
    elif deg > 160:
        kind = "head_on" if ca == cb == "front" else "sideswipe"
    else:
        kind = "angle"
    return kind, {"A": ca, "B": cb}


def relation(ah: float, bh: float) -> str:
    deg = math.degrees(abs((bh - ah + math.pi) % (2 * math.pi) - math.pi))
    return "same" if deg < 45 else "opposite" if deg > 135 else "crossing"


def approach_of(h: float) -> str:
    if abs(math.sin(h)) > abs(math.cos(h)):
        return "N" if math.sin(h) > 0 else "S"
    return "E" if math.cos(h) > 0 else "W"


def signal_pos(approach: str, half: float) -> tuple[float, float]:
    far, corner = half + 8.0, half + 1.4
    return {"N": (corner, far), "S": (-corner, -far), "E": (far, -corner), "W": (-far, corner)}[approach]


OPPOSITE = {"green": "red", "green_arrow": "red", "yellow": "red", "red": "green", "unknown": "unknown"}


# ------------------------------------------------------------------ main entry
@dataclass
class Reconstruction:
    scene: dict
    report: dict
    light_states: list[str]  # per extracted frame, the light facing A
    other_track: int


def reconstruct(*, case_id: str, sha: str, location_type: str, fps: int, clip_start_s: float, impact_t_clip: float,
                frame_paths: list, dets: Detections, points, width_m: float, length_m: float,
                tap: tuple[int, float, float] | None, lanes_per_dir: int | None = None,
                progress=lambda f, msg: None) -> Reconstruction:
    n = len(frame_paths)
    if n < 5:
        raise ReconstructionError("Need at least 5 frames to reconstruct.")
    t = np.arange(n) / fps
    H = homography(points, width_m, length_m)
    cam = solve_camera(H, dets.width, dets.height)
    warnings = list(cam.warnings)
    impact_frame = int(round(impact_t_clip * fps))

    # --- the other vehicle (needed first: its boxes are masked out of the ego-motion features)
    other = pick_other_track(dets, tap, impact_frame)
    boxes = other_boxes(dets, other)
    other_cls = Counter(o.cls for o in boxes.values()).most_common(1)[0][0] if boxes else "car"
    size_b = SIZES.get(other_cls, SIZES["car"])
    size_a = SIZES["car"]

    # --- ego-motion
    bev = make_bev(cam, lane_lateral_range(cam, width_m, length_m))
    steps: list[EgoStep] = []
    prev = cv2.cvtColor(cv2.imread(str(frame_paths[0])), cv2.COLOR_BGR2GRAY)
    for i in range(1, n):
        cur = cv2.cvtColor(cv2.imread(str(frame_paths[i])), cv2.COLOR_BGR2GRAY)
        m = np.full(prev.shape, 255, np.uint8)
        for o in dets.frames[i - 1].objects:
            if o.cls in ("car", "truck", "bus", "motorcycle", "person"):
                x1, y1, x2, y2 = (int(c) for c in o.bbox)
                pad = 10
                m[max(0, y1 - pad):y2 + pad, max(0, x1 - pad):x2 + pad] = 0
        st = ego_step(prev, cur, cam, bev, m)
        steps.append(st)
        prev = cur
        if i % 5 == 0:
            progress(40 * i / n, f"Measuring the camera car's motion ({i}/{n})")
    jolt = {impact_frame - 2 + k for k in range(5)}  # step i is frame i -> i+1
    poses, ego_ok = integrate_ego(steps, fps, skip=jolt)
    if ego_ok < 0.6 * (n - 1):
        warnings.append(f"Camera motion was measured on only {ego_ok} of {n - 1} frame pairs; gaps were bridged.")

    # Camera car: centre is behind the camera.
    a_meas = [poses[i, :2] - CAM_AHEAD_OF_CENTRE_M * np.array([math.cos(poses[i, 2]), math.sin(poses[i, 2])]) for i in range(n)]
    a_states, a_sig = kalman_smooth(t, a_meas, [0.12] * n, accel_std=2.5)
    a_head = headings(a_states)

    # --- other vehicle: two passes (second uses its estimated heading for the depth push-back)
    progress(55, "Projecting the other vehicle onto the road")
    z, sig = measure_other(boxes, cam, poses, n, size_b, None, impact_frame)
    if sum(1 for v in z if v is not None) < 3:
        raise ReconstructionError("The other vehicle was not seen clearly on the road in enough frames (need 3).")
    b_states, b_sig = kalman_smooth(t, z, sig, accel_std=6.0)
    b_head = headings(b_states)
    z, sig = measure_other(boxes, cam, poses, n, size_b, b_head, impact_frame)
    b_states, b_sig = kalman_smooth(t, z, sig, accel_std=6.0)
    b_head = headings(b_states)
    other_frames = sum(1 for v in z if v is not None)

    # --- impact
    t_imp, gap = find_impact(t, a_states, a_head, b_states, b_head, size_a, size_b, impact_t_clip)
    if gap > 0:
        warnings.append(f"The reconstructed footprints come within {gap:.1f} m but don't touch; impact set at closest approach.")
    if abs(t_imp - impact_t_clip) > 0.6:
        warnings.append(f"Track contact ({t_imp:.1f} s) and the confirmed impact ({impact_t_clip:.1f} s) disagree.")

    # --- align to the road template
    template = TEMPLATES.get(location_type, "straight_multilane")
    lanes = lanes_per_dir or (2 if template == "straight_multilane" else 1)
    lw = float(width_m) if 2.5 <= width_m <= 4.5 else 3.66
    half = lanes * lw
    k_imp = int(np.clip(round(t_imp * fps), 0, n - 1))
    pre = slice(0, max(1, k_imp - 3))
    shift = np.zeros(2)
    # Rotate so the camera car's early heading is exactly north (drift-free start), then shift.
    rot = math.pi / 2 - float(np.mean(a_head[pre][: max(1, min(10, k_imp))]))
    c, s = math.cos(rot), math.sin(rot)
    Rm = np.array([[c, -s], [s, c]])
    a_xy = a_states[:, :2] @ Rm.T
    b_xy = b_states[:, :2] @ Rm.T
    a_v = a_states[:, 2:] @ Rm.T
    b_v = b_states[:, 2:] @ Rm.T
    a_head, b_head = a_head + rot, b_head + rot
    shift[0] = lw / 2 - float(np.mean(a_xy[pre, 0]))
    b_first = next((i for i in range(n) if z[i] is not None), 0)
    rel = relation(float(a_head[min(b_first, k_imp)]), float(b_head[min(b_first, k_imp)]))
    a_nose_imp = a_xy[k_imp] + size_a[0] / 2 * np.array([math.cos(a_head[k_imp]), math.sin(a_head[k_imp])])
    if template.startswith("intersection"):
        if rel == "crossing":
            b_pre = b_xy[b_first:max(b_first + 1, k_imp - 2)]
            east = math.cos(float(np.mean(b_head[b_first:max(b_first + 1, k_imp - 2)]))) > 0
            shift[1] = -(float(np.mean(b_pre[:, 1])) + (lw / 2 if east else -lw / 2))
        elif rel == "opposite":
            shift[1] = -(float(a_nose_imp[1]) + 0.7 * lw)
        else:
            shift[1] = -(float(a_nose_imp[1]) + 30.0)
    a_xy, b_xy = a_xy + shift, b_xy + shift
    a_nose_imp = a_nose_imp + shift

    # --- signal state
    lights = signal_timeline(dets, cam)
    known = [s for s in lights if s != "unknown"]
    signals: list[dict] = []
    inferred: list[str] = []
    if template == "intersection_signal_4way":
        a_app = approach_of(float(a_head[0]))
        b_app = approach_of(float(b_head[min(b_first, k_imp)]))
        a_states_seg = segments(lights, t)
        signals.append({"id": "SA", "pos": list(signal_pos(a_app, half)), "faces": "A", "states": a_states_seg})
        same_axis = (a_app in "NS") == (b_app in "NS")
        b_seg = a_states_seg if same_axis else [{"t": p["t"], "s": OPPOSITE[p["s"]]} for p in a_states_seg]
        signals.append({"id": "SB", "pos": list(signal_pos(b_app, half)), "faces": "B", "states": b_seg})
        inferred.append("SB")
        if not known:
            warnings.append("No traffic light colour could be read in the clip; signal state is unknown.")

    # --- post-impact: replace the (unobservable, jolted) motion with a shared slide to rest
    ma, mb = size_a[0] * size_a[1], size_b[0] * size_b[1]
    va, vb = a_v[k_imp], b_v[k_imp]
    vc = (ma * va + mb * vb) / (ma + mb)
    for i in range(k_imp + 1, n):
        dt_ = t[i] - t[k_imp]
        sp = float(np.linalg.norm(vc))
        stop = sp / 6.0 if sp > 0 else 0.0
        tt = min(dt_, stop)
        d = (sp * tt - 3.0 * tt * tt) * (vc / sp if sp > 0 else 0)
        v_now = vc * max(0.0, 1 - tt / stop) if stop > 0 else vc * 0
        a_xy[i], b_xy[i] = a_xy[k_imp] + d, b_xy[k_imp] + d
        a_v[i], b_v[i] = v_now, v_now
        a_sig[i] = max(a_sig[i], 0.5)
        b_sig[i] = max(b_sig[i], 0.8)
        b_head[i] = b_head[k_imp]
        a_head[i] = a_head[k_imp]

    # --- resample to 30 Hz for a smooth replay
    def track(xy, v, hd, sg) -> list[dict]:
        out_fps = 30
        tt = np.arange(0, t[-1] + 1e-9, 1 / out_fps)
        cs = [CubicSpline(t, xy[:, 0]), CubicSpline(t, xy[:, 1])]
        sp = np.hypot(v[:, 0], v[:, 1])
        return [{"t": round(float(q), 4), "x": round(float(cs[0](q)), 3), "y": round(float(cs[1](q)), 3),
                 "heading": round(float(np.interp(q, t, hd)), 4), "speed": round(float(max(0.0, np.interp(q, t, sp))), 3),
                 "sigma": round(float(np.interp(q, t, sg)), 3)} for q in tt]

    b_type = SCENE_TYPE.get(other_cls, "car")
    closing = float(np.linalg.norm(a_v[max(0, k_imp - 1)] - b_v[max(0, k_imp - 1)]))
    kind, contact = classify_impact(float(a_head[k_imp]), float(b_head[k_imp]), a_xy[k_imp], b_xy[k_imp])
    scene = {
        "case_id": case_id, "evidence_sha256": sha, "fps": 30, "duration_s": round(float(t[-1]), 3),
        "clip_offset_s": round(float(clip_start_s), 3),
        "road": {"template": template, "lanes_per_dir": lanes, "lane_width_m": round(lw, 3), "stop_line_offset_m": 7.5},
        "signals": signals,
        "vehicles": [
            {"id": "A", "type": "car", "size": list(size_a), "color": COLORS["A"], "track": track(a_xy, a_v, a_head, a_sig)},
            {"id": "B", "type": b_type, "size": list(size_b), "color": COLORS["B"], "track": track(b_xy, b_v, b_head, b_sig)},
        ],
        "impact": {"t": round(t_imp, 3), "pos": [round(float(a_nose_imp[0]), 3), round(float(a_nose_imp[1]), 3)],
                   "type": kind, "closing_speed": round(closing, 2), "contact": contact},
    }

    conf = 0.9
    conf -= 0.15 if cam.focal_source == "assumed" else 0
    conf -= 0.2 * max(0.0, 1 - ego_ok / max(1, n - 1) / 0.8)
    conf -= 0.1 if gap > 0.5 else 0
    conf -= 0.1 if other_frames < 10 else 0
    report = {
        "evidence_sha256": sha, "other_track": other, "other_cls": other_cls, "focal_px": round(cam.f, 1),
        "focal_source": cam.focal_source, "camera_height_m": None if cam.cam_height is None else round(cam.cam_height, 2),
        "ego_frames_ok": ego_ok, "ego_frames_total": n - 1, "other_frames": other_frames,
        "signal_source": "detected" if known else "none", "signals_inferred": inferred,
        "confidence": round(float(np.clip(conf, 0.3, 0.95)), 2), "warnings": warnings,
    }
    progress(95, "Scene built")
    return Reconstruction(scene=scene, report=report, light_states=lights, other_track=other)
