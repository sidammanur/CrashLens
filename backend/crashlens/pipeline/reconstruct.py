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
from dataclasses import dataclass, field, replace

import cv2
import numpy as np
from filterpy.kalman import KalmanFilter
from scipy.interpolate import PchipInterpolator
from shapely.affinity import rotate, translate
from shapely.geometry import box as shp_box

from .. import perf, vehicles
from .plausibility import mark_unreliable
from ..schemas import Detections, DetObject
from .decode import open_video

# Vehicle types (sizes, the camera-height prior, labels) come from crashlens/vehicle_types.yaml. These names are
# kept for callers that index them by an old or a new id.
CAMERA_HEIGHT = {k: vehicles.get(k).camera_height_m for k in vehicles.ALL_IDS}  # (min, max, typical) metres
VEHICLE_LABEL = {k: vehicles.get(k).label.lower() for k in vehicles.ALL_IDS}
HEIGHT_EDGE = 0.1  # within this share of the range from either end = "near the edge of the prior"
DEFAULT_HFOV_DEG = 110.0  # typical dashcam (plan: 120-140 diagonal-ish); used when H can't give the focal length
CAM_AHEAD_OF_CENTRE_M = 0.9  # windshield-mounted dashcam sits ~0.9 m ahead of the car's centre
PIXEL_ERR = 1.5  # px: how far a box's bottom edge wobbles
SIZES = {k: vehicles.size(k) for k in vehicles.ALL_IDS}
COLORS = {"A": "#3b82f6", "B": "#ef4444"}
TEMPLATES = {
    "intersection_signal": "intersection_signal_4way",
    "intersection_stop": "intersection_stop_4way",
    "multilane_road": "straight_multilane",
    "parking_lot": "parking_aisle",
}


def default_lanes(location_type: str) -> int:
    """Lanes per direction when the user hasn't confirmed a count: two on a straight road, one elsewhere."""
    return 2 if TEMPLATES.get(location_type, "straight_multilane") == "straight_multilane" else 1


class ReconstructionError(ValueError):
    pass


# ------------------------------------------------------------------ calibration geometry
def homography(points: Sequence[Sequence[float]], width_m: float, length_m: float) -> np.ndarray:
    """Image -> road-rectangle metres. Points: near-left, near-right, far-right, far-left."""
    img = np.float32(points)
    if not np.all(np.isfinite(img)):
        raise ReconstructionError("Place all four corners on the picture.")
    quad = img.reshape(-1, 1, 2)
    if not cv2.isContourConvex(quad) or abs(cv2.contourArea(quad)) < 100:
        raise ReconstructionError(
            "The four corners must form a four-sided shape on the road, placed in order: near-left, near-right, "
            "far-right, "
            "far-left."
        )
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


IMPLAUSIBLE_PENALTY = 0.15  # confidence lost per vehicle with physically implausible samples (plausibility.py)

CORNER_NAMES = ("near-left", "near-right", "far-right", "far-left")


MIN_PAINT_CONTRAST = 12.0  # paint must stand out from the road by at least this much (paint-image levels)...
PAINT_NOISE_K = 5.0  # ...and by this many times the road's own noise next to the click (robust sigma)
YELLOW_GAIN = 1.5  # weight of yellow chroma (Lab b* above a*) added to the luminance in the paint image
SNAP_WIN = 8  # px: the search radius on a sharp picture of ordinary resolution
SNAP_REF_W = 1280  # picture width at or above which SNAP_WIN is used


def paint_image(img: np.ndarray) -> np.ndarray:
    """One channel in which lane paint stands out from asphalt: luminance (white paint), plus yellow chroma for yellow
    paint, whose luminance is often close to grey asphalt. A grey picture is used as it is."""
    if img.ndim == 2:
        return img.astype(np.float32)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    a, b = lab[..., 1] - 128.0, lab[..., 2] - 128.0
    yellow = np.clip(b - np.abs(a), 0.0, None)  # yellow: b* high with a* near 0 (rust and brick have a* > 0)
    return gray + YELLOW_GAIN * yellow


def snap_window(p: np.ndarray) -> int:
    """Search radius for this picture: SNAP_WIN at SNAP_REF_W wide or more, growing as sqrt(SNAP_REF_W / width) up to
    twice that on a low-resolution picture (a cropped broadcast panel), where a click is less precise in pixels. Blur
    is measured on the paint itself (edge_spread) and widens the stripe and edge checks, not the search."""
    w = p.shape[1]
    return int(round(SNAP_WIN * float(np.clip(math.sqrt(SNAP_REF_W / max(w, 1)), 1.0, 2.0))))


def edge_spread(prof: np.ndarray, i0: int, i1: int, base: float, peak: float) -> float:
    """Blur of a paint stripe, in px: how many pixels its outer edges take to rise from 20 % to 80 % of the contrast
    (about 1 on a sharp picture, several on a soft or heavily compressed one)."""
    lo, hi = base + 0.2 * (peak - base), base + 0.8 * (peak - base)
    widths = []
    for step, start in ((-1, i0), (1, i1)):
        k, n = start, 0
        while 0 <= k < len(prof) and prof[k] > lo:
            n += prof[k] < hi
            k += step
        widths.append(n)
    return float(max(1, np.mean(widths)))


def snap_one(
    g: np.ndarray, u: float, v: float, win: int = SNAP_WIN
) -> tuple[tuple[float, float], bool, str | None, float | None]:
    """One clicked corner onto the lane paint: ((u, v) refined or as clicked, moved?, why not, paint contrast).
    g is the paint image (paint_image); a grey picture works too (white paint only)."""
    h, w = g.shape[:2]
    ui, vi = int(round(u)), int(round(v))
    if not (4 * win < ui < w - 4 * win and win + 2 < vi < h - win - 2):
        return (float(u), float(v)), False, "too close to the edge of the picture to look for paint", None
    # Lateral search on the click's own rows only: a wider band of rows lets the corner jump to other paint
    # (the next dash, the edge line), which measurably hurt accuracy in the sample sweep.
    row = g[vi - 1 : vi + 2, ui - win : ui + win + 1].mean(axis=0)
    around = g[vi - 1 : vi + 2, ui - 4 * win : ui + 4 * win + 1].mean(axis=0)
    base = float(np.median(around))
    # The road's own texture and compression noise, from neighbouring-pixel differences (robust sigma): flat paint and
    # flat road both give ~0, so paint covering much of the window doesn't raise the bar; texture and noise do.
    noise = 1.4826 * float(np.median(np.abs(np.diff(around)))) / math.sqrt(2)
    need = max(MIN_PAINT_CONTRAST, PAINT_NOISE_K * noise)
    contrast = float(row.max()) - base
    if contrast < need:
        return (
            (float(u), float(v)),
            False,
            f"no lane paint within {win} px of the click (contrast {contrast:.0f}, needs {need:.0f})",
            contrast,
        )
    # Bright runs on the wider profile; runs split by a gap of at most win // 2 px are one marking (a double centre
    # line: two stripes, a small gap), which may reach past the search window. Only markings that overlap it count.
    level = base + 0.5 * contrast
    bright = np.nonzero(around > level)[0] - 3 * win  # in `row` coordinates (0 .. 2 * win)
    runs = _merge_double(np.split(bright, np.nonzero(np.diff(bright) > 1)[0] + 1), win)
    runs = [r for r in runs if r[-1] >= 0 and r[0] <= 2 * win]
    run = min(runs, key=lambda r: abs(r.mean() - win))
    blur = edge_spread(around, int(run[0]) + 3 * win, int(run[-1]) + 3 * win, base, float(around.max()))
    double = bool(np.any(around[run + 3 * win] <= level))  # a merged double line has a gap inside
    if not _is_paint(g, vi, ui - win + int(run[0]), ui - win + int(run[-1]), level, blur, double):
        return (
            (float(u), float(v)),
            False,
            "this looks like a curb or road edge, not painted lane line, so the click was kept",
            contrast,
        )
    wts = np.clip(around[run + 3 * win] - base, 0.0, None)
    u2 = ui - win + float((run * wts).sum() / wts.sum())
    c = int(round(u2))
    col = g[vi - win : vi + win + 1, max(0, c - 1) : c + 2].mean(axis=1)
    span = min(2 * max(1, round(blur)), win)  # a blurred edge is spread over more rows (at most the search radius)
    grad = col[:-span] - col[span:]  # positive where paint is above and road below
    j = int(np.argmax(grad))
    v2 = float(v)
    if grad[j] > 0.5 * contrast and not double:  # a double centre line is solid (and its centre column is the gap)
        off = 0.0
        if 0 < j < len(grad) - 1:  # sub-pixel peak
            a, b, d = grad[j - 1], grad[j], grad[j + 1]
            den = a - 2 * b + d
            off = 0.5 * (a - d) / den if abs(den) > 1e-6 else 0.0
        v2 = vi - win + j + span / 2 + off
    if abs(u2 - u) <= win and abs(v2 - v) <= win:
        return (float(u2), float(v2)), True, None, float(contrast)  # plain floats: the report is written as JSON
    return (
        (float(u), float(v)),
        False,
        f"paint found but more than {win} px away, so the click was kept",
        float(contrast),
    )


def _merge_double(runs: list[np.ndarray], win: int) -> list[np.ndarray]:
    """Two stripes separated by a gap no wider than the narrower stripe (or win // 2 px) are one marking: a double
    centre line. Its centre is the lane boundary."""
    out: list[np.ndarray] = []
    for r in runs:
        if len(r) == 0:
            continue
        if out:
            gap = int(r[0]) - int(out[-1][-1]) - 1
            if gap <= max(win // 2, min(len(r), len(out[-1]))):
                out[-1] = np.arange(int(out[-1][0]), int(r[-1]) + 1)
                continue
        out.append(r)
    return out


PAINT_MAX_WIDTH_FRAC = 0.035  # lane paint is a thin stripe: at most this share of the picture's width (min 12 px)


def _is_paint(
    g: np.ndarray, vi: int, x0: int, x1: int, level: float, blur: float = 1.0, double: bool = False
) -> bool:
    """A bright run on row vi is lane paint if it is a thin ridge: it ends within a few pixels on both sides (a curb
    or the edge of the road is a step: bright on one side only), and it is narrow (a sidewalk or a strip of concrete
    is wide)."""
    h, w = g.shape[:2]
    prof = g[max(0, vi - 1) : vi + 2].mean(axis=0)
    max_w = int(max(12, PAINT_MAX_WIDTH_FRAC * w) + 2 * (blur - 1))  # blur widens the stripe on both sides
    if double:
        max_w *= 2  # two stripes and the gap between them
    while x0 > 0 and prof[x0 - 1] > level and x1 - x0 <= max_w:
        x0 -= 1
    while x1 < w - 1 and prof[x1 + 1] > level and x1 - x0 <= max_w:
        x1 += 1
    if x1 - x0 + 1 > max_w or x0 <= 0 or x1 >= w - 1:
        return False
    side = max(3, (x1 - x0 + 1) // 2)
    left = prof[max(0, x0 - 1 - side) : x0 - 1]
    right = prof[x1 + 2 : x1 + 2 + side]
    return bool(len(left) and len(right) and left.mean() < level and right.mean() < level)


KEPT_WEIGHT = 0.5  # a corner the user kept by hand ("Keep my click"): not refined onto paint, half a snapped corner


def paint_score(n_snapped: int, n_kept: int = 0) -> float:
    """How many calibration corners rest on painted lane lines: snapped corners count 1, kept clicks KEPT_WEIGHT."""
    return n_snapped + KEPT_WEIGHT * n_kept


def calibration_source(corners_source: str, n_snapped: int, n_kept: int = 0) -> str:
    """Which error model a case's margins use: auto-placed corners -> "auto"; the user's corners with a paint score of
    at least 2 (snapped corners, kept clicks at half) -> "clicked"; otherwise -> "low_confidence" (the realistic
    model, penalised)."""
    if corners_source == "auto":
        return "auto"
    return "clicked" if paint_score(n_snapped, n_kept) >= 2 else "low_confidence"


def paint_penalty(n_snapped: int, n_kept: int = 0) -> float:
    """Confidence lost when the paint score is under 2: the calibration then rests on a curb or road edge, unchecked
    clicks and the lane width the user chose."""
    return 0.1 if paint_score(n_snapped, n_kept) < 2 else 0.0


def apply_kept(corners: list[dict], confirmed: Sequence[bool] | None) -> int:
    """Mark the corners the user kept by hand (only those that did not snap: a snapped corner needs no keeping).
    Returns how many were kept."""
    for k, c in enumerate(corners):
        c["kept"] = bool(confirmed and k < len(confirmed) and confirmed[k] and not c["snapped"])
    return sum(1 for c in corners if c["kept"])


def snap_corners(
    img: np.ndarray, points: Sequence[Sequence[float]], win: int | None = None
) -> tuple[list[tuple[float, float]], int]:
    """Move each clicked corner onto the lane paint: sideways to the centre of the nearest painted line (white or
    yellow), and, on a dashed line, along it to the dash's near edge (paint above, road below). A corner only moves
    when the paint clearly stands out within the search radius; a click on a solid line keeps its position along it.
    img: the frame (colour, or grey). Returns the refined points and how many moved."""
    g = paint_image(img)
    win = win or snap_window(g)
    res = [snap_one(g, u, v, win) for u, v in points]
    return [r[0] for r in res], sum(1 for r in res if r[1])


def corner_report(img: np.ndarray, points: Sequence[Sequence[float]], win: int | None = None) -> list[dict]:
    """Per corner: snapped onto paint or not, and why not."""
    g = paint_image(img)
    win = win or snap_window(g)
    out = []
    for name, (u, v) in zip(CORNER_NAMES, points):
        (u2, v2), moved, why, contrast = snap_one(g, u, v, win)
        out.append(
            {
                "corner": name,
                "snapped": moved,
                "reason": why,
                "contrast": None if contrast is None else round(contrast, 1),
                "at": [round(u2, 1), round(v2, 1)],
            }
        )
    return out


def quad_problems(points: Sequence[Sequence[float]]) -> list[str]:
    """Shape checks of a road rectangle seen in perspective: near corners below far ones, left of right, and the
    near edge wider than the far one (parallel lane lines converge with distance)."""
    (nlx, nly), (nrx, nry), (frx, fry), (flx, fly) = [tuple(map(float, p)) for p in points]
    out = []
    if not (nly > fly and nry > fry):
        out.append("Corners 1 and 2 (near) must be lower in the picture than 3 and 4 (far).")
    if not (nlx < nrx and flx < frx):
        out.append("Corners 1 and 4 must be on the left line, 2 and 3 on the right line.")
    near_w, far_w = nrx - nlx, frx - flx
    if near_w > 0 and far_w > 0 and far_w >= near_w:
        out.append("The far edge is as wide as the near edge: the lines should get closer with distance.")
    quad = np.float32(points).reshape(-1, 1, 2)
    if not cv2.isContourConvex(quad):
        out.append("The four corners cross over: place them in order near-left, near-right, far-right, far-left.")
    return out


def length_from_lens(
    points: Sequence[Sequence[float]],
    width_m: float,
    img_w: int,
    img_h: int,
    hfov_deg: float,
    with_height: bool = False,
):
    """Distance along the lane between the near and far pairs of points, for a lane marked only by its two lines
    (no dash to measure). The lines' vanishing point fixes the camera's tilt, the lane width fixes the scale, and
    an assumed lens angle (hfov) fixes the focal length.
    Points: near-left, near-right, far-right, far-left (image pixels)."""
    f = (img_w / 2) / math.tan(math.radians(hfov_deg) / 2)
    K = np.array([[f, 0, img_w / 2], [0, f, img_h / 2], [0, 0, 1.0]])
    Ki = np.linalg.inv(K)
    P = [np.array([u, v, 1.0]) for u, v in points]
    left, right = np.cross(P[0], P[3]), np.cross(P[1], P[2])  # image lines along the lane
    vp = np.cross(left, right)
    if abs(vp[2]) < 1e-9:
        raise ReconstructionError("The two lane lines must converge (mark them where they get closer with distance).")
    d = Ki @ (vp / vp[2])
    d /= np.linalg.norm(d)  # lane direction in camera coordinates
    if d[2] < 0:
        d = -d
    cross = Ki @ P[1] - Ki @ P[0]  # roughly across the lane, near pair
    n = np.cross(d, cross)  # ground-plane normal (up to sign)
    n /= np.linalg.norm(n)
    if n[1] > 0:  # camera y points down: the ground normal toward the camera has negative y
        n = -n

    def on_ground(p: np.ndarray) -> np.ndarray:  # ray hits the plane n.X = -1 (camera 1 unit above)
        ray = Ki @ p
        t = -1.0 / float(n @ ray)
        return ray * t

    g = [on_ground(p) for p in P]
    scale = width_m / float(np.linalg.norm(g[1] - g[0]))  # metres per unit (camera height = scale)
    near = (g[0] + g[1]) / 2
    far = (g[3] + g[2]) / 2
    length = float((far - near) @ d) * scale
    if not 0.5 < length < 80.0:
        raise ReconstructionError(
            "Couldn't get a sensible distance from these lines; place the far points further away."
        )
    return (length, scale) if with_height else length


LENS_RANGE_DEG = (90.0, 130.0)  # dashcam lens angles a user is likely to have


def lens_sensitivity(
    points, width_m: float, img_w: int, img_h: int, hfov_used: float, speed_ms: float, length_assumed: bool
) -> dict:
    """How much the camera car's speed would change if the lens angle were anywhere in LENS_RANGE_DEG.
    With a dash-measured rectangle the homography is fixed by the clicks and the rectangle's size, so speeds don't
    depend on the lens at all. Without dashes the rectangle's length comes from the lens angle (length_from_lens),
    and every distance along the road, so every speed, scales with it."""
    if not length_assumed:
        return {
            "depends_on_lens": False,
            "speed_mph_range": None,
            "penalty": 0.0,
            "text": "Speeds come from the dashes you measured; the lens angle doesn't affect them.",
        }
    try:
        used = length_from_lens(points, width_m, img_w, img_h, hfov_used)
        ls = [length_from_lens(points, width_m, img_w, img_h, h) for h in LENS_RANGE_DEG]
    except ReconstructionError:
        return {
            "depends_on_lens": True,
            "speed_mph_range": None,
            "penalty": 0.2,
            "text": "Speeds rest on an assumed lens angle and the sensitivity could not be computed.",
        }
    v = [speed_ms * 2.23694 * L / used for L in ls]
    lo, hi = min(v), max(v)
    mid = speed_ms * 2.23694
    penalty = round(min(0.25, 0.5 * (hi - lo) / max(mid, 1e-6)), 3)
    return {
        "depends_on_lens": True,
        "speed_mph_range": [round(lo, 1), round(hi, 1)],
        "penalty": penalty,
        "text": f"If the lens is {LENS_RANGE_DEG[0]:.0f}-{LENS_RANGE_DEG[1]:.0f}° instead of {hfov_used:.0f}°, the "
        "camera "
        f"car's speed would be {lo:.0f}-{hi:.0f} mph instead of {mid:.0f} mph.",
    }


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
    height_edge: bool = False  # recovered height near the edge of the vehicle type's plausible range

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


def solve_camera(
    H: np.ndarray,
    width: int,
    height: int,
    height_range: tuple[float, float] = (0.9, 3.0),
    vehicle: str | None = None,
    fallback_hfov_deg: float | None = None,
) -> Camera:
    """Recover focal length and camera pose from H (principal point at the image centre). A focal length is only
    accepted if the camera height it implies is plausible for the camera car (height_range); otherwise the lens the
    calibration assumed (fallback_hfov_deg: the user's lens angle or camera type) is used."""
    hfov_fallback = DEFAULT_HFOV_DEG if fallback_hfov_deg is None else float(fallback_hfov_deg)
    h_lo, h_hi = height_range
    who = f"a {VEHICLE_LABEL.get(vehicle, vehicle)}" if vehicle else "a dashcam"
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
    f_default = (width / 2) / math.tan(math.radians(hfov_fallback) / 2)
    f, source, pose = f_default, "assumed", None
    for fc in cands:
        if 0.2 * width < fc < 3.0 * width:
            p = _pose_from_h(H, fc, cx, cy)
            if p is not None and h_lo < p[1][2] < h_hi:  # camera height plausible for this vehicle type
                f, source, pose = fc, "homography", p
                break
    if pose is None:
        pose = _pose_from_h(H, f_default, cx, cy)
        warnings.append(
            "The lens angle couldn't be measured from the lane you marked, so a typical "
            f"{hfov_fallback:.0f}° lens was assumed. Distances along the road may be off; marking a "
            "longer stretch of lane helps."
        )
    # Which side of the horizon is road: the bottom-centre pixel is road.
    _, w = apply_h(H, np.array([[cx, height - 1]]))
    w_sign = float(np.sign(w[0])) or 1.0
    edge = False
    if pose is not None:
        R, C = pose
        axis = R.T @ np.array([0.0, 0.0, 1.0])  # optical axis in road coordinates
        # Forward = the lane direction (the rectangle's long axis, exact by construction): the camera car drives
        # along its lane. The optical axis's yaw from a hand-clicked rectangle is weakly constrained, and a few
        # degrees of error would shift a car 25 m ahead sideways by metres. It is kept only as a sanity check.
        fwd = np.array([0.0, 1.0])
        yaw_deg = math.degrees(math.atan2(axis[0], axis[1]))
        if abs(yaw_deg) > 12:
            warnings.append(
                f"The camera seems to point {abs(yaw_deg):.0f}° away from the lane you marked. Check that the four "
                "corners sit on your own lane's two lines."
            )
        foot, cam_h = C[:2].copy(), float(C[2])
        edge = False
        if not h_lo < cam_h < h_hi:
            warnings.append(
                f"From the lane you marked, the camera would be {cam_h:.2f} m above the road, which isn't possible for "
                f"{who} ({h_lo:.1f}-{h_hi:.1f} m). The corners are probably off: adjust them, or check the lane width."
            )
        elif min(cam_h - h_lo, h_hi - cam_h) < HEIGHT_EDGE * (h_hi - h_lo):
            edge = True
            warnings.append(
                f"From the lane you marked, the camera would be {cam_h:.2f} m above the road, close to the limit for "
                f"{who} ({h_lo:.1f}-{h_hi:.1f} m). Distances may be off: check the corners and the lane width."
            )
    else:
        g, _ = apply_h(H, np.array([[cx, height - 1]]))
        fwd, foot, cam_h = np.array([0.0, 1.0]), g[0] - np.array([0.0, 2.5]), None
        warnings.append(
            "The camera's position couldn't be worked out from the lane you marked, so a rough estimate was used (low "
            "confidence). Adjust the corners."
        )
    return Camera(
        H=H,
        width=width,
        height=height,
        f=float(f),
        focal_source=source,
        foot=foot,
        fwd=fwd,
        cam_height=cam_h,
        w_sign=w_sign,
        warnings=warnings,
        height_edge=pose is not None and edge,
    )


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
        return cv2.remap(
            img,
            self.mapx,
            self.mapy,
            cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0,
        )

    def px_to_ego(self) -> np.ndarray:
        return np.array([[BEV_RES, 0, self.x0], [0, -BEV_RES, BEV_Y[1]], [0, 0, 1]])


def lane_lateral_range(cam: Camera, width_m: float, length_m: float, pad: float = 0.3) -> tuple[float, float]:
    """Lateral extent (ego x) of road we know is flat: the calibrated lane plus one lane to its left.

    Curbs, sidewalks and verges sit above the road plane and would read as faster motion, so ego-motion stays on
    pavement. In right-hand traffic the lane to the left is always pavement (the next lane or the oncoming one),
    and it keeps road texture in view when a vehicle ahead in our own lane blocks it (rear-end setups)."""
    corners = np.array([[0, 0], [width_m, 0], [width_m, length_m], [0, length_m]], dtype=float)
    xs = (corners - cam.foot) @ cam.right
    return float(xs.min() - width_m - pad), float(xs.max() + pad)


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
    ok = (
        np.isfinite(u)
        & np.isfinite(v)
        & (u >= 0)
        & (u < cam.width - 1)
        & (v >= 0)
        & (v < cam.height - 1)
        & (w_road > 0)
    )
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
    fwd_ok: bool = True  # False: the road patch has too little detail across the direction of travel to fix it


_FAIL = EgoStep(np.zeros(2), 0.0, False, 0)


def ego_step(
    g0: np.ndarray,
    g1: np.ndarray,
    cam: Camera,
    bev: Bev,
    box_mask: np.ndarray | None = None,
    init: np.ndarray | None = None,
) -> EgoStep:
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
    m0[-int(3.0 / BEV_RES) :, :] = 0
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
        cc, W = cv2.findTransformECC(
            b0, b1, W, cv2.MOTION_EUCLIDEAN, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 120, 1e-5), m0, 5
        )
    except cv2.error:
        return _FAIL
    if cc < 0.3:
        return EgoStep(np.zeros(2), 0.0, False, int(100 * cc))
    # Aperture check: lines running along the lane say nothing about forward motion. Forward is only measured
    # when enough of the patch's gradient energy runs across the direction of travel.
    sel = m0 > 0
    gy = cv2.Sobel(b0, cv2.CV_32F, 0, 1)[sel]
    gx = cv2.Sobel(b0, cv2.CV_32F, 1, 0)[sel]
    fwd_ok = float((gy * gy).sum()) / max(1e-6, float((gx * gx).sum() + (gy * gy).sum())) > 0.2
    A = bev.px_to_ego()
    M = A @ np.vstack([W, [0, 0, 1]]) @ np.linalg.inv(A)  # maps ego coords in frame i -> frame i+1
    Rs = M[:2, :2]
    ts = M[:2, 2]
    rot_static = math.atan2(Rs[1, 0], Rs[0, 0])
    # Static points: p1 = Rs p0 + ts = Re^T (p0 - d)  =>  Re = Rs^T, d = -Re ts
    Re = Rs.T
    d = -Re @ ts
    return EgoStep(d=d, dtheta=-rot_static, ok=True, inliers=int(100 * cc), fwd_ok=fwd_ok)


def _hampel(x: np.ndarray, window: int = 7, k: float = 3.0, floor: float = 0.0) -> np.ndarray:
    out = x.copy()
    half = window // 2
    for i in range(len(x)):
        w = x[max(0, i - half) : i + half + 1]
        w = w[np.isfinite(w)]
        if len(w) == 0:
            continue
        med = float(np.median(w))
        mad = 1.4826 * float(np.median(np.abs(w - med)))
        if np.isfinite(x[i]) and abs(x[i] - med) > k * mad + floor:
            out[i] = med  # outlier -> local median; gaps (NaN) are left for the caller to bridge
    return out


def ground_roi(cam: "Camera", near: float = 2.5, far: float = 25.0, lateral: float = 8.0) -> np.ndarray:
    """Image pixels whose road projection lies in a band ahead of the car (uint8 mask)."""
    step = 4
    us, vs = np.meshgrid(np.arange(0, cam.width, step), np.arange(0, cam.height, step))
    ego, valid = cam.pix_to_ego(np.c_[us.ravel(), vs.ravel()].astype(np.float64))
    ok = valid & (ego[:, 1] > near) & (ego[:, 1] < far) & (np.abs(ego[:, 0]) < lateral)
    small = ok.reshape(us.shape).astype(np.uint8) * 255
    return cv2.resize(small, (cam.width, cam.height), interpolation=cv2.INTER_NEAREST)


def ego_step_features(g0: np.ndarray, g1: np.ndarray, cam: "Camera", mask: np.ndarray) -> EgoStep:
    """Rigid road motion from tracked ground corners (cracks, marking ends, patches): Lucas-Kanade between two
    consecutive video frames, both ends projected to the road, RANSAC similarity fit."""
    fail = EgoStep(np.zeros(2), 0.0, False, 0)
    # Asphalt is low-contrast: local contrast equalisation makes cracks and patches trackable.
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    g0, g1 = clahe.apply(g0), clahe.apply(g1)
    pts = cv2.goodFeaturesToTrack(g0, maxCorners=400, qualityLevel=0.005, minDistance=5, mask=mask, blockSize=5)
    if pts is None or len(pts) < 10:
        return fail
    lk = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    p1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, pts, None, **lk)
    p0r, st2, _ = cv2.calcOpticalFlowPyrLK(g1, g0, p1, None, **lk)
    good = (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm(pts - p0r, axis=2).ravel() < 0.7)
    if good.sum() < 10:
        return fail
    e0, v0 = cam.pix_to_ego(pts[good].reshape(-1, 2))
    e1, v1 = cam.pix_to_ego(p1[good].reshape(-1, 2))
    keep = v0 & v1
    if keep.sum() < 10:
        return fail
    M, inl = cv2.estimateAffinePartial2D(
        e0[keep].astype(np.float32),
        e1[keep].astype(np.float32),
        method=cv2.RANSAC,
        ransacReprojThreshold=0.08,
        maxIters=2000,
        confidence=0.995,
    )
    if M is None or inl is None or int(inl.sum()) < 10:
        return fail
    a, b = float(M[0, 0]), float(M[1, 0])
    sc = math.hypot(a, b)
    if not 0.9 < sc < 1.1:
        return fail
    Rs = np.array([[a, -b], [b, a]]) / sc
    Re = Rs.T
    return EgoStep(d=-Re @ M[:, 2], dtheta=-math.atan2(b, a), ok=True, inliers=int(inl.sum()))


FEATURE_STATIC_PX = (
    3.0  # a corner moving less than this over the window rides with the camera (hood, mirrors, overlays)
)


def ego_window_features(frames: list[np.ndarray], cam: "Camera", mask: np.ndarray) -> EgoStep:
    """Rigid road motion over a short window of consecutive frames: ground corners are chained frame to frame with
    Lucas-Kanade, then the start and end positions are projected to the road and fitted (RANSAC similarity).

    Corners that barely move in the image ride with the camera (hood, mirrors, dashboard, burned-in overlays,
    the edge of a composite's video panel) and are never road. If they are the majority and no consistent moving
    group exists, the car is standing still; if they are a minority they are dropped. The fit must then explain
    the majority of the moving corners, otherwise the window is unmeasured (a tight cluster of a few corners
    is not the road)."""
    fail = EgoStep(np.zeros(2), 0.0, False, 0)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    gs = [clahe.apply(f) for f in frames]
    pts = _spread_corners(gs[0], mask)
    if pts is None or len(pts) < 12:
        return fail
    lk = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    start = pts.copy()
    cur = pts
    alive = np.ones(len(pts), bool)
    for a, b in zip(gs, gs[1:]):
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(a, b, cur, None, **lk)
        back, st2, _ = cv2.calcOpticalFlowPyrLK(b, a, nxt, None, **lk)
        alive &= (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm(cur - back, axis=2).ravel() < 0.7)
        cur = nxt
    s0, s1 = start[alive].reshape(-1, 2), cur[alive].reshape(-1, 2)
    if len(s0) < 12:
        return fail
    static = np.linalg.norm(s1 - s0, axis=1) < FEATURE_STATIC_PX
    moving = int((~static).sum())
    fit = _fit_moving(s0[~static], s1[~static], cam) if moving >= max(10, 0.2 * len(s0)) else None
    if fit is not None:  # a consistent moving group can't be faked by structure riding with the camera
        return fit
    # Standing still: most corners are still, including those on the far part of the road. A hood, mirrors or a
    # composite's panel edges sit at the bottom and sides of the view; the far road moves whenever the car does.
    far = s0[:, 1] < np.median(s0[:, 1])
    if static.mean() > 0.5 and far.any() and static[far].mean() > 0.5:
        return EgoStep(np.zeros(2), 0.0, True, int(static.sum()))
    return fail


def _dominant_forward(e0: np.ndarray, e1: np.ndarray) -> EgoStep | None:
    """Fallback when no rigid fit explains most corners (3D clutter, an imprecise homography): the dominant forward
    motion of the moving corners, if at least half of them agree with it within 20 %. No yaw from this estimate."""
    car = -(e1 - e0)  # static road points move backwards in the car's frame by the car's own motion
    fwd = float(np.median(car[:, 1]))
    if fwd <= 0:
        return None
    agree = np.abs(car[:, 1] - fwd) <= 0.2 * fwd
    if agree.sum() < max(10, 0.5 * len(car)):
        return None
    return EgoStep(d=np.array([float(np.median(car[agree, 0])), fwd]), dtheta=0.0, ok=True, inliers=int(agree.sum()))


def _spread_corners(gray: np.ndarray, mask: np.ndarray, total: int = 500, strips: int = 4) -> np.ndarray | None:
    """Corners spread over horizontal strips of the mask, each with its own quota: a high-contrast hood or
    dashboard at the bottom of the frame can't take every corner and starve the low-contrast road."""
    rows = np.nonzero(mask.any(axis=1))[0]
    if len(rows) == 0:
        return None
    edges = np.linspace(rows[0], rows[-1] + 1, strips + 1).astype(int)
    found = []
    for r0, r1 in zip(edges, edges[1:]):
        m = np.zeros_like(mask)
        m[r0:r1] = mask[r0:r1]
        if not m.any():
            continue
        p = cv2.goodFeaturesToTrack(
            gray, maxCorners=total // strips, qualityLevel=0.005, minDistance=5, mask=m, blockSize=5
        )
        if p is not None:
            found.append(p)
    return np.concatenate(found).astype(np.float32) if found else None


def _fit_moving(s0: np.ndarray, s1: np.ndarray, cam: "Camera") -> EgoStep | None:
    """Similarity fit of moving corners on the road; None unless it explains the majority of them."""
    e0, v0 = cam.pix_to_ego(s0)
    e1, v1 = cam.pix_to_ego(s1)
    keep = v0 & v1
    if keep.sum() < 10:
        return None
    a0, a1 = e0[keep].astype(np.float32), e1[keep].astype(np.float32)
    thr = max(0.12, 0.08 * float(np.median(np.linalg.norm(a1 - a0, axis=1))))  # tolerance grows with the motion
    M, inl = cv2.estimateAffinePartial2D(
        a0, a1, method=cv2.RANSAC, ransacReprojThreshold=thr, maxIters=2000, confidence=0.995
    )
    if M is None or inl is None or int(inl.sum()) < max(10, 0.5 * len(a0)):
        return _dominant_forward(a0, a1)
    a_, b_ = float(M[0, 0]), float(M[1, 0])
    sc = math.hypot(a_, b_)
    if not 0.85 < sc < 1.15:
        return None
    Re = (np.array([[a_, -b_], [b_, a_]]) / sc).T
    return EgoStep(d=-Re @ M[:, 2], dtheta=-math.atan2(b_, a_), ok=True, inliers=int(inl.sum()))


LINE_STEP_M = 0.05
LINE_MIN_PX_PER_M = 1.0  # sample a lane line only where a metre of road spans at least this many pixels (measured: 2.0
# raised the synthetic own-speed median error to 4.3 % / 6.8 % at ±1.5 / ±3 px clicks, 1.0 gives 3.3 % / 5.6 %; on the
# bridge
# clip both leave 0 % false zeros, which the zero-shift rule below handles)
LINE_MIN_SPEED_MS = 3.0  # slower than ~7 mph the line-scan can't tell markings from image-fixed structure
LINE_STATIC_MARGIN = 0.05  # a moving match must beat the zero-shift (image-fixed) match by this much correlation


def line_scan_speeds(
    grays: list[np.ndarray],
    cam: "Camera",
    width_m: float,
    hood_row: int | None,
    near: float = 3.0,
    far: float = 40.0,
    boxes: list[list[tuple[float, float, float, float]]] | None = None,
    fps: float = 30.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Forward motion per video frame from the painted lane lines ("line-scan speedometer").

    Brightness is sampled along each calibrated lane line every 5 cm on the road (from just above the hood out to
    `far`). Anything static in the image (windshield reflections, dirt, glare) is removed by subtracting each
    sample's median over time; what remains are markings sliding toward the camera. The shift that best re-aligns
    consecutive profiles is the distance travelled, in metres. Returns (metres per frame, confidence 0-1) arrays of
    length len(grays) - 1; confidence 0 where it couldn't tell."""
    n = len(grays)
    ys = np.arange(near, far, LINE_STEP_M)
    Hinv = np.linalg.inv(cam.H)
    profiles = []
    for x_line in (0.0, width_m):
        pts = []
        for dx in (-0.06, 0.0, 0.06):  # a narrow band across the paint
            g = np.c_[np.full_like(ys, x_line + dx), ys, np.ones_like(ys)] @ Hinv.T
            pts.append(g[:, :2] / g[:, 2:3])
        uv = np.stack(pts)  # (3, N, 2)
        valid = (uv[..., 0] >= 0).all(0) & (uv[..., 0] < cam.width - 1).all(0) & (uv[..., 1] >= 0).all(0)
        # Far away a 3 m dash shrinks to a few pixels and compression blocks / exposure changes (fixed in the image)
        # dominate the profile: keep only samples where the road is resolved.
        step_px = np.linalg.norm(np.diff(uv[1], axis=0), axis=1)
        valid &= np.r_[step_px, step_px[-1:]] / LINE_STEP_M >= LINE_MIN_PX_PER_M
        if hood_row is not None:
            valid &= (uv[..., 1] < hood_row - 2).all(0)
        mapx = uv[..., 0].astype(np.float32)
        mapy = uv[..., 1].astype(np.float32)
        prof = np.stack([cv2.remap(gr, mapx, mapy, cv2.INTER_LINEAR).astype(np.float32).mean(axis=0) for gr in grays])
        prof[:, ~valid] = np.nan
        if boxes is not None:  # a vehicle covering the line moves at its own speed: blank those samples
            cu, cv_ = uv[1, :, 0], uv[1, :, 1]
            for t, bl in enumerate(boxes[: len(grays)]):
                for x1, y1, x2, y2 in bl:
                    pad = 12
                    hit = (cu >= x1 - pad) & (cu <= x2 + pad) & (cv_ >= y1 - pad) & (cv_ <= y2 + pad + 0.25 * (y2 - y1))
                    prof[t, hit] = np.nan
        profiles.append(prof)
    P = np.concatenate(profiles, axis=1)  # (n, 2N): both lines side by side (a gap separates them below)
    # remove the static part per sample (reflections etc.), over a sliding 2 s window
    half = 30
    D = np.empty_like(P)
    for t in range(n):
        lo, hi = max(0, t - half), min(n, t + half + 1)
        D[t] = P[t] - np.nanmedian(P[lo:hi], axis=0)
    N = len(ys)
    max_shift = int(1.6 / LINE_STEP_M)  # up to 1.6 m per frame (~48 m/s at 30 fps)
    min_shift = max(1, int(math.ceil(LINE_MIN_SPEED_MS / fps / LINE_STEP_M)))
    speeds = np.zeros(n - 1)
    conf = np.zeros(n - 1)
    for t in range(n - 1):
        best, best_k, scores = -1.0, 0, []
        for k in range(0, max_shift + 1):
            # markings move toward the camera: profile(t+1)[y] ~ profile(t)[y + k]
            num = den_a = den_b = 0.0
            for line in (0, 1):
                a = D[t, line * N + k : (line + 1) * N]
                b = D[t + 1, line * N : (line + 1) * N - k]
                ok = np.isfinite(a) & np.isfinite(b)
                if ok.sum() < 40:
                    continue
                a, b = a[ok] - a[ok].mean(), b[ok] - b[ok].mean()
                num += float(a @ b)
                den_a += float(a @ a)
                den_b += float(b @ b)
            sc = num / math.sqrt(den_a * den_b) if den_a > 0 and den_b > 0 else -1.0
            scores.append(sc)
            if sc > best:
                best, best_k = sc, k
        # best match among shifts fast enough to be told apart from image-fixed structure
        moving = scores[min_shift:]
        best_k = min_shift + int(np.argmax(moving)) if moving else 0
        best = scores[best_k] if moving else -1.0
        off = 0.0
        if 0 < best_k < len(scores) - 1:  # sub-sample peak
            a_, b_, c_ = scores[best_k - 1], scores[best_k], scores[best_k + 1]
            den = a_ - 2 * b_ + c_
            off = 0.5 * (a_ - c_) / den if abs(den) > 1e-9 else 0.0
        speeds[t] = (best_k + off) * LINE_STEP_M
        # The best match at zero shift is structure fixed in the image (compression blocks, exposure, glare) that the
        # temporal median didn't remove, never evidence of a stop: when the car really stands still for a second the
        # median removes the markings and nothing is left to correlate. Leave it unmeasured.
        conf[t] = max(0.0, best) if best > scores[0] + LINE_STATIC_MARGIN else 0.0
    return speeds, conf


def scaled_camera(cam: Camera, s: float) -> Camera:
    """The same camera for an image resized by s: pixel p_s = s * p, so H_s = H @ diag(1/s, 1/s, 1). Road
    coordinates (and the sign of w) are unchanged, so everything measured in metres is directly comparable."""
    return replace(
        cam,
        H=cam.H @ np.diag([1.0 / s, 1.0 / s, 1.0]),
        width=int(round(cam.width * s)),
        height=int(round(cam.height * s)),
        f=cam.f * s,
    )


def ego_from_video(
    video_path,
    src_fps: float,
    t0: float,
    n_out: int,
    out_fps: int,
    cam: "Camera",
    bev: "Bev",
    static_mask: np.ndarray | None,
    dets: Detections,
    impact_t_clip: float,
    progress=lambda f, msg: None,
    line_width_m: float = 3.66,
    hood_row: int | None = None,
    crop: tuple[int, int, int, int] | None = None,
    mask_out: list | None = None,
) -> tuple[np.ndarray, int, int] | None:
    """Ego-motion at the video's own frame rate (smaller steps keep road texture matchable), returned as poses at
    the analysis frame times (out_fps). None if the video can't be read. Returns (poses, good steps, total steps)."""
    cap = open_video(str(video_path))
    if not cap.isOpened():
        return None
    try:
        start = int(round(t0 * src_fps))
        total = int(round((n_out - 1) / out_fps * src_fps))
        cap.set(cv2.CAP_PROP_POS_FRAMES, start)

        def view(f):  # the road camera's panel of an edited / broadcast video (Section 3), before anything else
            if crop is None:
                return f
            x, y, w_, h_ = crop
            return f[y : y + h_, x : x + w_]

        ok, frame = cap.read()
        if not ok:
            return None
        frame = view(frame)
        h, w = frame.shape[:2]
        if (w, h) != (cam.width, cam.height):
            return None
        roi = ground_roi(cam)
        scale = perf.ego_scale()  # (f) feature tracking on downscaled frames; geometry rescaled exactly
        if scale < 1.0:
            cam_s = scaled_camera(cam, scale)
            roi_s = ground_roi(cam_s)
        grays = [cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)]
        for _ in range(total):
            ok, frame = cap.read()
            if not ok:
                break
            grays.append(cv2.cvtColor(view(frame), cv2.COLOR_BGR2GRAY))
        steps: list[EgoStep] = []
        K = max(2, int(round(0.2 * src_fps)))  # window: 0.2 s of video
        for w0 in range(0, len(grays) - 1, K):
            win = grays[w0 : min(len(grays), w0 + K + 1)]
            if len(win) < 2:
                break
            m = np.full(win[0].shape, 255, np.uint8)
            if static_mask is not None and static_mask.shape == win[0].shape:
                m[static_mask > 0] = 0
            if hood_row is not None:  # the car's own hood / dashboard never moves with the road
                m[max(0, hood_row - 4) :, :] = 0
            k = min(len(dets.frames) - 1, int(round(w0 / src_fps * out_fps)))
            for o in dets.frames[k].objects:
                if o.cls in ("car", "truck", "bus", "motorcycle", "person"):
                    x1, y1, x2, y2 = (int(c) for c in o.bbox)
                    pad, shadow = 16, int(0.25 * (y2 - y1))
                    m[max(0, y1 - pad) : y2 + pad + shadow, max(0, x1 - pad) : x2 + pad] = 0
            if scale < 1.0:
                small = [cv2.resize(g, (cam_s.width, cam_s.height), interpolation=cv2.INTER_AREA) for g in win]
                m_s = cv2.resize(m, (cam_s.width, cam_s.height), interpolation=cv2.INTER_NEAREST)
                st = ego_window_features(small, cam_s, cv2.bitwise_and(m_s, roi_s))
            else:
                st = ego_window_features(win, cam, cv2.bitwise_and(m, roi))
            if not st.ok:  # fall back to bird's-eye alignment over the same window
                st = ego_step(win[0], win[-1], cam, bev, m)
            nstep = len(win) - 1
            # spread the window's motion evenly over its frames (integrate_ego works per frame)
            for _ in range(nstep):
                steps.append(
                    EgoStep(d=st.d / nstep, dtheta=st.dtheta / nstep, ok=st.ok, inliers=st.inliers, fwd_ok=st.fwd_ok)
                )
            progress(
                40 * (w0 + nstep) / max(1, len(grays)),
                f"Working out speeds and positions: your car's motion (frame {w0 + nstep} of {len(grays) - 1})",
            )
    finally:
        cap.release()
    if len(steps) < 3:
        return None
    # Painted lines pierce windshield reflections that defeat texture tracking: where the line-scan is confident,
    # it sets the forward component of each frame's motion.
    try:
        vbox = [
            [
                o.bbox
                for o in dets.frames[min(len(dets.frames) - 1, int(round(j / src_fps * out_fps)))].objects
                if o.cls in ("car", "truck", "bus", "motorcycle", "person")
            ]
            for j in range(len(steps) + 1)
        ]
        lspeed, lconf = line_scan_speeds(grays[: len(steps) + 1], cam, line_width_m, hood_row, boxes=vbox, fps=src_fps)
        for j, st in enumerate(steps):
            if j < len(lconf) and lconf[j] >= 0.5:
                d = st.d.copy() if st.ok else np.zeros(2)
                d[1] = lspeed[j]
                steps[j] = EgoStep(
                    d=d, dtheta=st.dtheta if st.ok else 0.0, ok=True, inliers=max(st.inliers, 50), fwd_ok=True
                )
    except Exception:  # noqa: BLE001 - the line-scan is an extra cue; the other estimators still stand
        pass
    imp = int(round(impact_t_clip * src_fps))
    jolt = set(range(imp - int(0.2 * src_fps), imp + int(0.5 * src_fps)))
    step_ok: list = []
    poses_hi, good = integrate_ego(steps, src_fps, skip=jolt, mask_out=step_ok)
    idx = [min(len(poses_hi) - 1, int(round(i / out_fps * src_fps))) for i in range(n_out)]
    if mask_out is not None:  # an analysis frame is measured if most source steps leading to it were
        mask_out.extend(
            [bool(step_ok and step_ok[0])]
            + [
                bool(np.mean(step_ok[max(0, a) : max(a + 1, b)]) >= 0.5)
                if step_ok[max(0, a) : max(a + 1, b)]
                else False
                for a, b in zip(idx, idx[1:])
            ]
        )
    return poses_hi[idx], good, len(steps)


SPEED_MAX_MS = 60.0  # fitted speed range 0-60 m/s (134 mph)
SPEED_RES_MS = 0.05  # speed levels of the fit
ACCEL_MAX_MS2 = 10.0  # ~1 g: the fitted speed can't change faster than this between steps
READING_CAP_MS = 2.5  # a reading further than this from the fitted speed costs no more (robust to outliers)


def robust_speed(readings_ms: np.ndarray, fps: float, reset: set[int] | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Forward speed per step (m/s) that best explains the readings under a physical limit on acceleration.

    Global fit (dynamic programming over speed levels): minimise the sum of truncated absolute errors to the
    readings, with |speed change| <= ACCEL_MAX_MS2 * dt between steps. Every reading costs at most
    READING_CAP_MS, so a run of spurious zeros can only pull the speed down if zeros outnumber the real readings
    over the time it would take to brake to zero and back at 1 g; no reading "seeds" the estimate, so the order
    of good and bad readings doesn't matter. NaN = no reading. `reset` = step indices where any jump is allowed
    (after the impact jolt the speed can legitimately change faster than 1 g). Returns (speed per step,
    mask of readings consistent with it)."""
    r = np.asarray(readings_ms, float)
    n = len(r)
    levels = np.arange(0.0, SPEED_MAX_MS + 1e-9, SPEED_RES_MS)
    k = max(1, int(math.ceil(ACCEL_MAX_MS2 / fps / SPEED_RES_MS)))
    tie = 1e-4  # per level of change: among equally good paths, prefer the smoothest (fills gaps flat)

    def emit(x: float) -> np.ndarray:
        return np.zeros_like(levels) if not np.isfinite(x) else np.minimum(np.abs(levels - max(0.0, x)), READING_CAP_MS)

    cost = emit(r[0])
    back = np.zeros((n, len(levels)), np.int32)
    idx = np.arange(len(levels))
    for i in range(1, n):
        if reset and i in reset:
            j = int(np.argmin(cost))
            back[i] = j
            cost = cost[j] + emit(r[i])
            continue
        best = np.full_like(cost, np.inf)
        arg = idx.copy()
        for sft in range(-k, k + 1):  # predecessor level = level + sft
            src = np.roll(cost, -sft) + tie * abs(sft)
            if sft > 0:
                src[-sft:] = np.inf
            elif sft < 0:
                src[:-sft] = np.inf
            better = src < best
            best[better] = src[better]
            arg[better] = idx[better] + sft
        back[i] = arg
        cost = best + emit(r[i])
    path = np.zeros(n, np.int32)
    path[-1] = int(np.argmin(cost))
    for i in range(n - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    v = levels[path]
    with np.errstate(invalid="ignore"):
        consistent = np.isfinite(r) & (np.abs(r - v) <= np.maximum(0.15 * v, 0.5))
    return v, consistent


def integrate_ego(
    steps: list[EgoStep], fps: float, skip: set[int] | None = None, mask_out: list | None = None
) -> tuple[np.ndarray, int]:
    """Per-frame camera pose [x, y, psi] (psi = heading of the car's forward axis). Forward motion comes from a
    global fit with bounded acceleration (robust_speed); sideways-slip and yaw outliers go to the local median and
    physically implausible steps are dropped. Returns poses and the count of good steps (forward readings
    consistent with the fitted speed)."""
    n = len(steps)
    fwd = np.array([s.d[1] if s.ok and s.fwd_ok else np.nan for s in steps])
    lat = np.array([s.d[0] if s.ok else np.nan for s in steps])
    yaw = np.array([s.dtheta if s.ok else np.nan for s in steps])
    skip = set(skip or ())
    for i in skip:
        if 0 <= i < n:
            fwd[i] = lat[i] = yaw[i] = np.nan
    if int(np.isfinite(fwd).sum()) == 0:
        raise ReconstructionError(
            "Your car's motion couldn't be measured: the road had nothing to follow from one frame to the next. A clip "
            "with visible road markings or texture is needed."
        )
    dt = 1.0 / fps
    with np.errstate(invalid="ignore"):
        fwd[fwd < -0.5 * dt] = np.nan  # no reversing at road speed
    reset = {i + 1 for i in skip if 0 <= i + 1 < n and (i + 1) not in skip}  # first step after the impact jolt
    v, consistent = robust_speed(fwd * fps, fps, reset=reset)
    ok = int(consistent.sum())
    if mask_out is not None:  # which steps rest on a reading consistent with the fit (the rest are bridged)
        mask_out.extend(bool(c) for c in consistent)
    lat = _hampel(lat, floor=0.08)
    yaw = _hampel(yaw, floor=math.radians(0.8))
    # Yaw and sideways slip: a car at road speed turns at most ~25 deg/s and barely slips sideways; a step that
    # breaks that (a vehicle or its shadow dragging the road alignment) is dropped rather than integrated.
    max_yaw = math.radians(25.0) * dt
    yref: list[float] = []
    for i in range(n):
        if not np.isfinite(yaw[i]):
            continue
        jump = abs(yaw[i] - float(np.median(yref[-5:]))) if yref else 0.0
        if abs(yaw[i]) > max_yaw or jump > math.radians(1.5) or abs(lat[i]) > 1.5 * dt:
            yaw[i] = lat[i] = np.nan
            continue
        yref.append(float(yaw[i]))
    fwd = v * dt  # fitted forward motion per step (gaps filled by the fit)
    # Sideways slip and yaw gaps: the median of the recent good steps (holding one stray value would keep turning).
    for arr in (lat, yaw):
        good_a = np.isfinite(arr)
        for i in range(n):
            if not good_a[i]:
                hist = [arr[j] for j in range(max(0, i - 8), i) if good_a[j]][-5:]
                arr[i] = float(np.median(hist)) if hist else 0.0
    poses = np.zeros((n + 1, 3))
    poses[0] = (0.0, 0.0, math.pi / 2)
    for i in range(n):
        x, y, psi = poses[i]
        f_u = np.array([math.cos(psi), math.sin(psi)])
        r_u = np.array([math.sin(psi), -math.cos(psi)])
        dx, dy = lat[i] * r_u + fwd[i] * f_u
        poses[i + 1] = (x + dx, y + dy, psi + yaw[i])
    return poses, ok


def remove_yaw_bias(poses: np.ndarray, upto: int) -> np.ndarray:
    """Re-integrate the poses with the median per-frame yaw change (over frames < upto) removed: on a straight road a
    steady yaw reading is measurement bias, and integrated it bends the whole scene into a curve."""
    n = len(poses)
    steps = []
    for i in range(n - 1):
        x, y, psi = poses[i]
        dx, dy = poses[i + 1, 0] - x, poses[i + 1, 1] - y
        f_u, r_u = np.array([math.cos(psi), math.sin(psi)]), np.array([math.sin(psi), -math.cos(psi)])
        steps.append((float(np.array([dx, dy]) @ r_u), float(np.array([dx, dy]) @ f_u), float(poses[i + 1, 2] - psi)))
    bias = float(np.median([d for _, _, d in steps[: max(1, upto)]]))
    out = np.zeros_like(poses)
    out[0] = poses[0]
    for i, (lat, fwd, dpsi) in enumerate(steps):
        x, y, psi = out[i]
        f_u, r_u = np.array([math.cos(psi), math.sin(psi)]), np.array([math.sin(psi), -math.cos(psi)])
        dxy = lat * r_u + fwd * f_u
        out[i + 1] = (x + dxy[0], y + dxy[1], psi + dpsi - bias)
    return out


def world_to_ego_xy(pose: np.ndarray, p: np.ndarray) -> np.ndarray:
    """World point -> the camera car's frame at `pose` (x right, y forward)."""
    x, y, psi = pose
    rel = np.asarray(p, float) - np.array([x, y])
    return np.array([rel @ np.array([math.sin(psi), -math.cos(psi)]), rel @ np.array([math.cos(psi), math.sin(psi)])])


def ego_to_world(pose: np.ndarray, ego: np.ndarray) -> np.ndarray:
    x, y, psi = pose
    f_u = np.array([math.cos(psi), math.sin(psi)])
    r_u = np.array([math.sin(psi), -math.cos(psi)])
    e = np.atleast_2d(ego)
    return np.c_[x + e[:, 0] * r_u[0] + e[:, 1] * f_u[0], y + e[:, 0] * r_u[1] + e[:, 1] * f_u[1]]


# ------------------------------------------------------------------ smoothing
def kalman_smooth(
    t: np.ndarray, z: list[np.ndarray | None], sig: list[float], accel_std: float
) -> tuple[np.ndarray, np.ndarray]:
    """Constant-velocity Kalman + RTS over all frames; None = no measurement. Returns states (n,4) and pos sigma
    (n,)."""
    n = len(t)
    first = next((i for i in range(n) if z[i] is not None), None)
    if first is None:
        raise ReconstructionError("no measurements to smooth")
    dt = float(np.median(np.diff(t))) if n > 1 else 0.1
    kf = KalmanFilter(dim_x=4, dim_z=2)
    kf.F = np.array([[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)
    kf.H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], dtype=float)
    G = np.array([[dt * dt / 2, 0], [0, dt * dt / 2], [dt, 0], [0, dt]])
    kf.Q = G @ G.T * accel_std**2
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
    # Before the first sighting: constant-velocity extrapolation backwards with growing uncertainty. The velocity
    # is the mean over the first second of observation: the very first smoothed state rests on far, noisy boxes.
    obs = [i - first for i in range(first, min(n, first + int(round(1.0 / dt)) + 1)) if z[i] is not None]
    v_back = xs[obs, 2:].mean(axis=0) if obs else xs[0, 2:]
    for i in range(first):
        back = t[first] - t[i]
        states[i] = [*(xs[0, :2] - v_back * back), *v_back]
        psig[i] = psig[first] + 0.6 * back
    return states, psig


def headings(states: np.ndarray, min_speed: float = 3.0) -> np.ndarray:
    """Heading from velocity, held while slower than `min_speed` (a slow car's velocity direction is mostly noise)."""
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
VEHICLE_CLS = ("car", "truck", "bus", "motorcycle")


def merge_fragments(dets: Detections, max_gap: int = 3) -> Detections:
    """One vehicle, one track: a track that ends and another that starts within `max_gap` frames at the same place
    and size (the tracker re-assigned the id, e.g. when the class flipped car -> truck) are merged into the first."""
    spans: dict[int, list[tuple[int, DetObject]]] = {}
    for f in dets.frames:
        for o in f.objects:
            if o.track is not None and o.cls in VEHICLE_CLS:
                spans.setdefault(o.track, []).append((f.i, o))
    order = sorted(spans, key=lambda k: spans[k][0][0])
    canon = {k: k for k in order}

    def root(k: int) -> int:
        while canon[k] != k:
            k = canon[k]
        return k

    for b in order:
        fb, ob = spans[b][0]
        for a in order:
            if a == b or root(a) == root(b):
                continue
            la, oa = spans[a][-1]
            if not 0 < fb - la <= max_gap:
                continue
            ca = np.array([(oa.bbox[0] + oa.bbox[2]) / 2, (oa.bbox[1] + oa.bbox[3]) / 2])
            cb = np.array([(ob.bbox[0] + ob.bbox[2]) / 2, (ob.bbox[1] + ob.bbox[3]) / 2])
            da = math.hypot(oa.bbox[2] - oa.bbox[0], oa.bbox[3] - oa.bbox[1])
            db = math.hypot(ob.bbox[2] - ob.bbox[0], ob.bbox[3] - ob.bbox[1])
            if np.linalg.norm(ca - cb) < 0.6 * max(da, db) and 0.5 < db / max(da, 1e-6) < 2.0:
                canon[root(b)] = root(a)
                break
    remap = {k: root(k) for k in canon}
    if all(k == v for k, v in remap.items()):
        return dets
    frames = [
        f.model_copy(
            update={"objects": [o.model_copy(update={"track": remap.get(o.track, o.track)}) for o in f.objects]}
        )
        for f in dets.frames
    ]
    tracks = []
    for t in dets.tracks:
        r = remap.get(t.track, t.track)
        if r != t.track:
            continue
        members = [k for k, v in remap.items() if v == r]
        objs = [o for k in members for _, o in spans.get(k, [])]
        idx = [i for k in members for i, _ in spans.get(k, [])]
        cls = Counter(o.cls for o in objs).most_common(1)[0][0] if objs else t.cls
        tracks.append(
            t.model_copy(
                update={
                    "first": min(idx, default=t.first),
                    "last": max(idx, default=t.last),
                    "n": len(idx) or t.n,
                    "cls": cls,
                }
            )
        )
    return dets.model_copy(update={"frames": frames, "tracks": tracks})


def rank_candidates(dets: Detections, impact_frame: int, window_s: float = 1.5) -> list[dict]:
    """Which tracked vehicle is the other party? Image-space cues over the `window_s` before impact (no calibration
    needed, so the ranking can be shown before the user clicks the lane):
      closing  - growth rate of the box height (1/s; 1 / closing = time to contact),
      nearness - how low the box bottom reaches in the frame at the last sighting (0 top .. 1 bottom),
      converge - how fast the box centre moves toward the frame's centre column (A's path), in half-widths/s.
    A candidate is plausible if it is seen in the last 0.5 s, and is either closing (time to contact < 4 s) or
    already very near, and is in or converging on A's path."""
    fps = dets.fps
    lo = max(0, impact_frame - int(round(window_s * fps)))
    recent = max(0, impact_frame - int(round(0.5 * fps)))
    W, Hh = dets.width, dets.height
    by: dict[int, list[tuple[int, DetObject]]] = {}
    for f in dets.frames[lo : impact_frame + 1]:
        for o in f.objects:
            if o.track is not None and o.cls in VEHICLE_CLS:
                by.setdefault(o.track, []).append((f.i, o))
    out = []
    for tr, seq in by.items():
        if len(seq) < 3:
            continue
        t = np.array([i / fps for i, _ in seq])
        hgt = np.array([max(1.0, o.bbox[3] - o.bbox[1]) for _, o in seq])
        off = np.array([abs((o.bbox[0] + o.bbox[2]) / 2 - W / 2) / (W / 2) for _, o in seq])
        closing = float(np.polyfit(t, np.log(hgt), 1)[0])
        converge = float(-np.polyfit(t, off, 1)[0])
        last_i, last = seq[-1]
        nearness = last.bbox[3] / Hh
        seen_recently = sum(1 for i, _ in seq if i >= recent) >= 2
        in_path = off[-1] < 0.6 or converge > 0.05
        ttc = 1 / closing if closing > 1e-3 else None
        plausible = bool(seen_recently and in_path and ((ttc is not None and ttc < 4.0) or nearness > 0.85))
        score = 2.0 * min(max(closing, 0.0), 2.0) + 1.5 * nearness + max(converge, 0.0) + (0.5 if plausible else 0.0)
        out.append(
            {
                "track": tr,
                "cls": Counter(o.cls for _, o in seq).most_common(1)[0][0],
                "plausible": plausible,
                "score": round(score, 3),
                "closing_per_s": round(closing, 3),
                "time_to_contact_s": None if ttc is None else round(ttc, 2),
                "nearness": round(nearness, 3),
                "converging_per_s": round(converge, 3),
                "last_frame": last_i,
                "bbox": [round(float(c), 1) for c in last.bbox],
            }
        )
    return sorted(out, key=lambda c: (not c["plausible"], -c["score"]))  # plausible first, then by score


class SwapSuspected(ReconstructionError):
    """The other vehicle's track may jump to a different vehicle close to the impact: the user must confirm it."""

    def __init__(self, frame: int, fps: int):
        self.frame = frame
        super().__init__(
            f"The other vehicle's track may switch to a different vehicle at {frame / fps:.1f} s (frame {frame}). "
            f"Tap the other vehicle on frame {frame} or later to confirm which one it is."
        )


def _hist(img: np.ndarray, box) -> np.ndarray | None:
    x1, y1, x2, y2 = (int(round(c)) for c in box)
    crop = img[max(0, y1) : max(0, y2), max(0, x1) : max(0, x2)]
    if crop.size == 0:
        return None
    h = cv2.calcHist([cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 8], [0, 180, 0, 256])
    return cv2.normalize(h, h).flatten()


def swap_suspects(boxes: dict[int, DetObject], images: dict[int, np.ndarray] | None = None) -> list[int]:
    """Frames where a track probably switched to another vehicle (the tracker's id hopped between two similar
    boxes): a position jump far beyond the track's usual step, a box-size jump, a reversal of the image-space
    velocity (two vehicles crossing paths), or a change of appearance (colour histogram) when frames are given.
    One car can't do any of these between two frames. Suspects within 3 frames of each other count once."""
    ks = sorted(boxes)
    if len(ks) < 4:
        return []
    c = np.array([[(boxes[k].bbox[0] + boxes[k].bbox[2]) / 2, (boxes[k].bbox[1] + boxes[k].bbox[3]) / 2] for k in ks])
    area = np.array(
        [max(1.0, (boxes[k].bbox[2] - boxes[k].bbox[0]) * (boxes[k].bbox[3] - boxes[k].bbox[1])) for k in ks]
    )
    width = np.array([boxes[k].bbox[2] - boxes[k].bbox[0] for k in ks])
    gap = np.diff(ks).astype(float)
    step = np.diff(c, axis=0) / gap[:, None]  # px per frame, arriving at ks[1:]
    typical = float(np.median(np.linalg.norm(step, axis=1)))
    hists = {k: _hist(images[k], boxes[k].bbox) for k in ks if images is not None and k in images}
    out: list[int] = []
    for j in range(1, len(ks)):
        k = ks[j]
        jump = np.linalg.norm(c[j] - c[j - 1]) / gap[j - 1] > 3 * typical + 0.5 * width[j]
        ratio = area[j] / area[j - 1]
        # An approaching car's box grows faster and faster (area ~ 1/distance^2): judge the change against the
        # previous step's growth, not against 1 (on the left-turn sample the ratio climbs 1.13 ... 1.84 ... 2.2).
        trend = area[j - 1] / area[j - 2] if j >= 2 else 1.0
        resize = not (1 / 1.8 < ratio / trend < 1.8)
        before = step[max(0, j - 4) : j - 1].mean(axis=0) if j >= 2 else None
        after = step[j - 1 : j + 2].mean(axis=0)
        reverse = False
        here = step[j - 1]  # the step arriving at this frame: the first one that belongs to the other vehicle
        if before is not None and min(np.linalg.norm(before), np.linalg.norm(after), np.linalg.norm(here)) > 2:

            def cos(u, v):
                return float(u @ v) / (np.linalg.norm(u) * np.linalg.norm(v))

            reverse = cos(before, here) < math.cos(math.radians(120)) and cos(before, after) < math.cos(
                math.radians(120)
            )
        looks = False
        hb = [hists[x] for x in ks[max(0, j - 3) : j] if hists.get(x) is not None]
        ha = [hists[x] for x in ks[j : j + 3] if hists.get(x) is not None]
        if hb and ha:
            looks = (
                cv2.compareHist(
                    np.mean(hb, axis=0).astype(np.float32),
                    np.mean(ha, axis=0).astype(np.float32),
                    cv2.HISTCMP_BHATTACHARYYA,
                )
                > 0.5
            )
        if (jump or resize or reverse or looks) and not (out and k - out[-1] <= 3):
            out.append(k)
    return out


def resolve_swaps(
    boxes: dict[int, DetObject],
    suspects: list[int],
    tap_frame: int | None,
    impact_frame: int,
    fps: int,
    window_s: float = 2.0,
) -> list[int]:
    """Frames of the track that belong to the other vehicle. The track is split at each suspected swap and the
    segment holding the user's tap is kept; without a tap, a suspected swap within window_s of the impact must be
    confirmed (SwapSuspected), otherwise the segment closest to the impact is kept."""
    ks = sorted(boxes)
    cuts = sorted(s for s in suspects if ks and ks[0] < s <= ks[-1])
    if not cuts:
        return ks
    if tap_frame is None:
        near = [s for s in cuts if impact_frame - window_s * fps <= s <= impact_frame]
        if near:
            raise SwapSuspected(max(near), fps)
        anchor = min(ks[-1], impact_frame)  # the vehicle that was there just before the impact
    else:
        anchor = tap_frame
    lo = max([s for s in cuts if s <= anchor], default=ks[0])
    hi = min([s for s in cuts if s > anchor], default=ks[-1] + 1)
    return [k for k in ks if lo <= k < hi]


NEAR_B_M = 2.0  # a third vehicle's road point this close to the other vehicle's is in (near) contact
NEAR_A = (1.5, 3.0)  # ... or within this half-width / distance directly ahead of the camera car


class MultiVehicle(ReconstructionError):
    pass


def near_contact_vehicles(third: dict[int, list[tuple[float, float]]], b: list[tuple[float, float]]) -> list[int]:
    """Tracks (other than B) whose road points, frame by frame just before the impact (A's frame: x right, y ahead,
    metres), touch or nearly touch the other vehicle or sit right in front of the camera car."""
    out = []
    for tr, pts in third.items():
        hit = False
        for k, (x, y) in enumerate(pts):
            if abs(x) < NEAR_A[0] and 0 < y < NEAR_A[1]:
                hit = True
            if k < len(b) and b[k] is not None and math.hypot(x - b[k][0], y - b[k][1]) < NEAR_B_M:
                hit = True
        if hit:
            out.append(tr)
    return sorted(out)


class TapRequired(ReconstructionError):
    """More than one vehicle could be B (or none is clearly approaching): the user must tap it."""


def pick_other_track(dets: Detections, tap: tuple[int, float, float] | None, impact_frame: int) -> int:
    """The track the user tapped (box containing the tap, else the nearest box centre on that frame);
    without a tap, the vehicle track that is largest in frame around the impact."""
    if not dets.tracks:
        raise ReconstructionError(
            "No other vehicle was found in the clip, so the crash can't be rebuilt. The other vehicle has to be "
            "visible before the impact."
        )
    tracked = {t.track for t in dets.tracks}
    if tap is not None:
        fi, u, v = tap
        if not 0 <= fi < len(dets.frames):
            raise ReconstructionError("The tapped frame is outside the clip.")
        boxes = [o for o in dets.frames[fi].objects if o.track in tracked]
        if not boxes:
            raise ReconstructionError(
                "No tracked vehicle on the tapped frame; tap a frame where the other car is boxed."
            )
        inside = [o for o in boxes if o.bbox[0] <= u <= o.bbox[2] and o.bbox[1] <= v <= o.bbox[3]]
        if inside:
            return min(inside, key=lambda o: (o.bbox[2] - o.bbox[0]) * (o.bbox[3] - o.bbox[1])).track
        return min(
            boxes, key=lambda o: math.hypot((o.bbox[0] + o.bbox[2]) / 2 - u, (o.bbox[1] + o.bbox[3]) / 2 - v)
        ).track
    # No tap: only when exactly one vehicle is plausibly the other party (the UI still asks the user to confirm it).
    plausible = [c for c in rank_candidates(dets, impact_frame) if c["plausible"] and c["track"] in tracked]
    if len(plausible) == 1:
        return plausible[0]["track"]
    if not plausible:
        raise TapRequired(
            "No vehicle is clearly approaching yours before the impact: tap the other vehicle to continue."
        )
    raise TapRequired(
        "More than one vehicle could be the other car ("
        + ", ".join(f"#{c['track']}" for c in plausible)
        + "): tap the other vehicle to continue."
    )


def other_boxes(dets: Detections, track: int) -> dict[int, DetObject]:
    return {f.i: o for f in dets.frames for o in f.objects if o.track == track}


def measure_other(
    boxes: dict[int, DetObject],
    cam: Camera,
    poses: np.ndarray,
    n: int,
    size: tuple[float, float],
    heading_est: np.ndarray | None,
    impact_frame: int,
) -> tuple[list[np.ndarray | None], list[float]]:
    """World-position measurements of the other vehicle's centre per frame (None where unusable)."""
    L, W = size
    z: list[np.ndarray | None] = [None] * n
    sig = [5.0] * n
    hcam = cam.cam_height or 1.3
    pre: dict[int, tuple[np.ndarray, np.ndarray]] | None = None
    if perf.vec_proj():  # (e) every box's road-contact point through the homography in one call
        keys = [i for i in boxes if i < n and i < impact_frame]
        if keys:
            pts = np.array([[(boxes[i].bbox[0] + boxes[i].bbox[2]) / 2, boxes[i].bbox[3]] for i in keys])
            e_all, v_all = cam.pix_to_ego(pts)
            pre = {i: (e_all[k : k + 1], v_all[k : k + 1]) for k, i in enumerate(keys)}
    for i, o in boxes.items():
        # From the impact frame on, the camera is being jolted (the flat-road projection no longer holds) and the
        # motion is replaced by the post-impact model anyway: only measure up to the frame before impact.
        if i >= n or i >= impact_frame:
            continue
        x1, y1, x2, y2 = o.bbox
        if y2 >= cam.height - 3 or x1 <= 2 or x2 >= cam.width - 3:
            continue  # box cut off by the frame edge: its bottom isn't the road contact
        ego, valid = pre[i] if pre is not None else cam.pix_to_ego(np.array([[(x1 + x2) / 2, y2]]))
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
        if impact_frame - i <= 1:
            s *= 2  # the frame right before contact: boxes are huge and partly occluded
        sig[i] = s
    return z, sig


# ------------------------------------------------------------------ presentation only: the 3D replay
# Every other tracked road user, and each vehicle's paint colour. Facts, rules and verdicts never read scene["others"]
# or a vehicle's "paint" (tests/test_others.py: facts and verdicts are identical without them).
OTHER_TYPES = {
    "car": "compact_sedan",
    "truck": "box_truck",
    "bus": "bus",
    "motorcycle": "motorcycle",
    "person": "pedestrian",
}
PEDESTRIAN_SIZE = (0.5, 0.5)
MIN_OTHER_FRAMES = 4  # a road user seen on fewer analysis frames is too uncertain to draw
MAX_OTHERS = 40
PAINT_MIN_BOX_PX = 24  # boxes shorter than this are too small to read a colour from
PAINT_FRAMES = 4  # the colour comes from the vehicle's largest views (nearest: least haze)
PAINT_MAX_HUE_SPREAD = 25.0  # degrees: a coloured paint whose hue varies more than this between views is "uncertain"
PAINT_MAX_VALUE_SPREAD = 45.0  # a grey/white/black paint whose brightness varies more than this is "uncertain"
PAINT_CHROMATIC_SAT = 60  # HSV saturation (0-255) above which the paint counts as coloured


def sample_paint(image, boxes: dict[int, DetObject], max_frames: int = 8) -> str | None:
    """A vehicle's body colour: the median colour of the centre of its box (avoiding windows, wheels and the road),
    over its largest boxes; None when it can't be read reliably (few or tiny boxes, or the views disagree: the hue of a
    coloured paint, or the brightness of a grey one, varies too much, as with occlusion or a swap). image(i) -> BGR
    frame or None."""
    big = sorted(
        (i for i, o in boxes.items() if o.bbox[3] - o.bbox[1] >= PAINT_MIN_BOX_PX),
        key=lambda i: -(boxes[i].bbox[3] - boxes[i].bbox[1]),
    )[:max_frames]
    cols = []
    for i in big:
        img = image(i)
        if img is None:
            continue
        x1, y1, x2, y2 = boxes[i].bbox
        w, h = x2 - x1, y2 - y1
        crop = img[int(y1 + 0.4 * h) : int(y2 - 0.4 * h) + 1, int(x1 + 0.35 * w) : int(x2 - 0.35 * w) + 1]
        if crop.size:
            cols.append(np.median(crop.reshape(-1, 3), axis=0))
    if len(cols) < 2:
        return None
    arr = np.clip(np.array(cols[:PAINT_FRAMES]), 0, 255).astype(np.uint8)
    hsv = cv2.cvtColor(arr.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(float)
    if np.median(hsv[:, 1]) > PAINT_CHROMATIC_SAT:  # coloured: the hue must agree (reflections and haze shift the rest)
        ang = np.radians(hsv[:, 0] * 2)
        r_len = math.hypot(float(np.mean(np.cos(ang))), float(np.mean(np.sin(ang))))
        spread = math.degrees(math.sqrt(max(0.0, -2 * math.log(max(r_len, 1e-9)))))
        if spread > PAINT_MAX_HUE_SPREAD:
            return None
    elif float(hsv[:, 2].std()) > PAINT_MAX_VALUE_SPREAD:  # grey, white or black: the brightness must agree
        return None
    b, g, r = (int(round(v)) for v in np.median(arr.astype(float), axis=0))
    return f"#{r:02x}{g:02x}{b:02x}"


def other_road_users(
    dets: Detections,
    cam: Camera,
    poses: np.ndarray,
    t: np.ndarray,
    fps: float,
    exclude: set[int],
    impact_frame: int,
    to_scene,
    a_head_raw: np.ndarray,
    image,
) -> list[dict]:
    """Every tracked vehicle or person besides A and B, projected with the case's calibration and smoothed like B,
    in scene coordinates (to_scene(states, heading) -> (xy, v, heading)). Only where seen: measured frames and short
    gaps between them, up to the frame before impact."""
    n = len(t)
    out = []
    for tr in sorted(dets.tracks, key=lambda x: -x.n):
        if tr.track in exclude or tr.cls not in OTHER_TYPES or len(out) >= MAX_OTHERS:
            continue
        typ = OTHER_TYPES[tr.cls]
        size = PEDESTRIAN_SIZE if typ == "pedestrian" else vehicles.size(typ)
        boxes = other_boxes(dets, tr.track)
        z, sig = measure_other(boxes, cam, poses, n, size, None, impact_frame)
        seen = [z[i] is not None for i in range(n)]
        if sum(seen) < MIN_OTHER_FRAMES:
            continue
        states, ssig = kalman_smooth(t, z, sig, accel_std=2.0 if typ == "pedestrian" else 6.0)
        head = headings(states)
        if float(np.hypot(states[:, 2], states[:, 3]).max()) < 3.0:  # never moving: face along the road
            head = np.full(n, float(a_head_raw[next(i for i in range(n) if seen[i])]))
        xy, v, hd = to_scene(states, head)
        kinds = sample_kinds(seen, fps)
        track = [
            {
                "t": round(float(t[i]), 4),
                "x": round(float(xy[i, 0]), 3),
                "y": round(float(xy[i, 1]), 3),
                "heading": round(float(hd[i]), 4),
                "speed": round(float(np.hypot(v[i, 0], v[i, 1])), 3),
                "sigma": round(float(ssig[i]), 3),
                "kind": kinds[i],
            }
            for i in range(n)
            if kinds[i] != "assumed"
        ]
        out.append(
            {
                "track_id": tr.track,
                "cls": tr.cls,
                "type": typ,
                "size": list(size),
                "paint": None if typ == "pedestrian" else sample_paint(image, boxes),
                "track": track,
            }
        )
    return out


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
        vehicles = [o.bbox for o in f.objects if o.cls in VEHICLE_CLS]
        for o in f.objects:
            if o.cls != "traffic_light" or o.state in (None, "unknown"):
                continue
            x1, y1, x2, y2 = o.bbox
            # A "light" inside or across a vehicle is a taillight, brake light or a red car body, never a signal.
            a_l = max(1.0, (x2 - x1) * (y2 - y1))
            if any(
                max(0.0, min(x2, vx2) - max(x1, vx1)) * max(0.0, min(y2, vy2) - max(y1, vy1)) > 0.3 * a_l
                for vx1, vy1, vx2, vy2 in vehicles
            ):
                continue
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
                if abs(lateral) > 2.5 or z > 120:  # a head governing A's lane hangs within ~a lane of its path
                    continue
                votes[o.state] += area * o.conf * math.exp(-((lateral / 2.5) ** 2))
            else:
                if y2 > 0.65 * Hh or abs(u - W / 2) > 0.12 * W:
                    continue
                votes[o.state] += area * o.conf
        out.append(votes.most_common(1)[0][0] if votes else "unknown")
    # Persistence: a colour counts only where it was read in at least 3 frames within half a second; isolated
    # readings of tiny or ambiguous heads are noise, and an unreadable light must stay unknown.
    win = max(1, int(round(0.5 * dets.fps)))
    steady = []
    for i, st in enumerate(out):
        near = out[max(0, i - win) : i + win + 1]
        steady.append(st if st != "unknown" and near.count(st) >= 3 else "unknown")
    return majority(steady)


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


def find_impact(
    t: np.ndarray,
    a: np.ndarray,
    ah: np.ndarray,
    b: np.ndarray,
    bh: np.ndarray,
    sa: tuple[float, float],
    sb: tuple[float, float],
    t_hint: float,
    window: tuple[float, float] = (1.0, 0.3),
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


IMPACT_GAP_FAIL_M = 2.0  # footprints further apart than this at the confirmed impact: the positions are wrong


def lane_prior(
    xy: np.ndarray, v: np.ndarray, head: np.ndarray, t: np.ndarray, first: int, measured: list[bool], fps: float = 10.0
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Positions before a vehicle is first seen: it follows its own road (the scene axis, x or y, it was measured
    travelling along in its first second), at its measured speed along that axis, with its lateral position held and
    its heading along the road. Never its measured lateral motion run backwards."""
    xy, v, head = xy.copy(), v.copy(), head.copy()
    seen = [i for i in range(first, min(len(t), first + int(fps))) if measured[i]] or [first]
    mv = v[seen].mean(axis=0)
    ax = 0 if abs(mv[0]) > abs(mv[1]) else 1  # the road it is on
    sp = float(mv[ax])
    for i in range(first):
        xy[i] = xy[first]
        xy[i, ax] = xy[first, ax] - sp * (t[first] - t[i])
        v[i] = [sp, 0.0] if ax == 0 else [0.0, sp]
        head[i] = (0.0 if sp >= 0 else math.pi) if ax == 0 else (math.pi / 2 if sp >= 0 else -math.pi / 2)
    return xy, v, head


MAX_INTERP_GAP_S = 0.3  # a gap between measurements up to this long may be interpolated; longer is assumed


def sample_kinds(
    measured: list[bool], fps: float, max_gap_s: float = MAX_INTERP_GAP_S, contact: int | None = None
) -> list[str]:
    """Per frame: "measured", "interpolated" (inside a gap of at most max_gap_s between two measurements) or
    "assumed" (before the first or after the last measurement, or in a longer gap). The confirmed contact frame
    counts as a measurement boundary (the user confirms the impact time against the video), so the last <= 0.3 s
    before contact, where readings are excluded because the camera may already be jolting, can be interpolated;
    the contact frame itself and everything after it stay assumed."""
    n = len(measured)
    out = ["measured" if m else "assumed" for m in measured]
    idx = [i for i in range(n) if measured[i]]
    before = [i for i in idx if contact is not None and i < contact]
    if before and contact < n and (contact - before[-1] - 1) / fps <= max_gap_s:
        for i in range(before[-1] + 1, contact):  # the last reading before contact -> the contact moment
            out[i] = "interpolated"
    for a, b in zip(idx, idx[1:]):
        if 1 < b - a and (b - a - 1) / fps <= max_gap_s:
            for i in range(a + 1, b):
                out[i] = "interpolated"
    if contact is not None:  # never interpolate across the contact: what follows it is the crash
        for i in range(max(0, contact), n):
            if out[i] == "interpolated":
                out[i] = "assumed"
    return out


def impact_consistency(gap_m: float) -> tuple[float, str | None]:
    """(confidence penalty, warning) for the gap between the two footprints at the confirmed impact. Two vehicles
    that collided touch; more than IMPACT_GAP_FAIL_M apart means the reconstructed positions are wrong."""
    if gap_m <= 0:
        return 0.0, None
    if gap_m <= IMPACT_GAP_FAIL_M:
        return 0.1, f"In the rebuilt scene the two vehicles come within {gap_m:.1f} m at the impact but don't touch."
    return 0.25, (
        f"In the rebuilt scene the vehicles are still {gap_m:.1f} m apart at the impact time you set, so their "
        "positions are wrong. Anything that depends on where the vehicles were is unreliable: check the impact time "
        "and the corners."
    )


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
    if {ca, cb} == {"front", "rear"} and deg < 45:
        return "rear_end", {"A": ca, "B": cb}  # one car's front into the other's rear: rear-end, even if skewed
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


def attribute_lights(
    lights: Sequence[str], a_head: Sequence[float], a_app: str, b_app: str
) -> tuple[list[str], list[str], bool]:
    """Per frame: the light state for A's approach and for B's, from what the forward camera saw.

    The camera sees the lit faces of the heads that govern the approach it is travelling on at that moment
    (approach_of its heading then). A state counts for A's approach only while A is still on it; once A has turned
    onto another approach, what it sees governs that one. B's state comes from a frame on A's original approach by
    the phase rule (same axis: same state, crossing axis: opposite), or directly when A is on B's own approach;
    anything else is unknown. Returns (A's states, B's states, whether any B state was seen directly)."""
    same_axis = (a_app in "NS") == (b_app in "NS")
    sa, sb, seen_b = [], [], False
    for s_, h in zip(lights, a_head):
        now = approach_of(float(h))
        sa.append(s_ if now == a_app else "unknown")
        if now == b_app and s_ != "unknown":
            sb.append(s_)
            seen_b = True
        elif now == a_app:
            sb.append(s_ if same_axis else OPPOSITE[s_])
        else:
            sb.append("unknown")
    return sa, sb, seen_b


# ------------------------------------------------------------------ main entry
@dataclass
class Reconstruction:
    scene: dict
    report: dict
    light_states: list[str]  # per extracted frame, the light facing A
    other_track: int


def other_size_evidence(
    boxes: dict, cam: "Camera | None", impact_frame: int, width: int, height: int
) -> tuple[float | None, float | None, int]:
    """B's median height in metres, median box height/width, and how many whole boxes before the impact they come from.

    Height by similar triangles at the box's own depth: the bottom edge is on the road, so with the camera height h_c
    and the horizon row v_h (from H), a box top at row v_top is h_c * (1 - (v_top - v_h) / (v_bottom - v_h)) tall.
    Exact for the vehicle's near face; a roof below the camera reads slightly high (its far edge is the top row).
    None without a recovered camera height."""
    hs, asp = [], []
    for i, o in boxes.items():
        x1, y1, x2, y2 = o.bbox
        if i >= impact_frame or x1 <= 2 or y1 <= 2 or x2 >= width - 3 or y2 >= height - 3 or x2 - x1 < 4:
            continue  # after contact, or cut off by the frame edge
        asp.append((y2 - y1) / (x2 - x1))
        if cam is None or cam.cam_height is None:
            continue
        h = cam.H
        u = (x1 + x2) / 2
        if abs(h[2, 1]) < 1e-12:
            continue
        v_h = -(h[2, 0] * u + h[2, 2]) / h[2, 1]
        if y2 - v_h < 5:
            continue  # bottom at or near the horizon: too far to measure
        hs.append(cam.cam_height * (1 - (y1 - v_h) / (y2 - v_h)))
    return (float(np.median(hs)) if len(hs) >= 3 else None, float(np.median(asp)) if asp else None, len(asp))


LANE_REUSE_FRAMES = 3  # lane lines found on a frame are used up to 0.3 s (at 10 fps) either side


def lane_series(frame_paths: list, boxes: dict, hood_row: int | None, last: int, fps: float):
    """Per analysis frame up to `last`: the camera car's and the other vehicle's position across the camera car's lane
    (lanes, unwrapped across A's own line crossings; NaN where no painted lane lines were found nearby). A's position
    is the image centre column (the camera) at the lines' near row; B's is its box's bottom centre."""
    from . import lanepos

    n = len(frame_paths)
    lines: list = [None] * n
    width = None
    for i in range(min(n, last + 1)):
        img = cv2.imread(str(frame_paths[i]), cv2.IMREAD_GRAYSCALE)
        if img is not None:
            width = img.shape[1]
            lines[i] = lanepos.next_lines(img, lines[i - 1] if i else None, hood_row)
    a_rel, b_rel = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(min(n, last + 1)):
        near = [j for j in range(i - LANE_REUSE_FRAMES, i + LANE_REUSE_FRAMES + 1) if 0 <= j < n and lines[j]]
        if not near or width is None:
            continue
        pts = lines[min(near, key=lambda j: abs(j - i))]
        a_rel[i] = lanepos.rel(pts, width / 2, pts[0][1])
        if i in boxes:
            x1, _, x2, y2 = boxes[i].bbox
            b_rel[i] = lanepos.rel(pts, (x1 + x2) / 2, y2)
    idx = np.array(lanepos.lane_index(list(a_rel)), float)
    return a_rel + idx, b_rel + idx


def reconstruct(
    *,
    case_id: str,
    sha: str,
    location_type: str,
    fps: int,
    clip_start_s: float,
    impact_t_clip: float,
    frame_paths: list,
    dets: Detections,
    points,
    width_m: float,
    length_m: float,
    tap: tuple[int, float, float] | None,
    lanes_per_dir: int | None = None,
    calib_frame: int = 0,
    progress=lambda f, msg: None,
    static_mask: np.ndarray | None = None,
    length_assumed: bool = False,
    hfov_deg: float = 110.0,
    video_path=None,
    src_fps: float | None = None,
    crop: tuple[int, int, int, int] | None = None,
    left_line: str = "unknown",
    corners_source: str = "user",
    confirmed: Sequence[bool] | None = None,
    vehicle_type: str = "car",
    other_type: str | None = None,
    other_type_source: str | None = None,
) -> Reconstruction:
    n = len(frame_paths)
    if n < 5:
        raise ReconstructionError("At least 5 frames are needed. Set the impact time later in the clip.")
    t = np.arange(n) / fps
    homography(points, width_m, length_m)  # validate the user's shape first (clear error if it's not a quad)
    ref_img = cv2.imread(str(frame_paths[min(max(0, calib_frame), n - 1)]), cv2.IMREAD_COLOR)  # colour: yellow paint
    snapped, n_snapped = snap_corners(ref_img, points) if ref_img is not None else (list(points), 0)
    corners = corner_report(ref_img, points) if ref_img is not None else []
    try:
        H = homography(snapped, width_m, length_m)
    except ReconstructionError:
        H, n_snapped = homography(points, width_m, length_m), 0
    cam = solve_camera(
        H,
        dets.width,
        dets.height,
        height_range=vehicles.camera_height_range(vehicle_type),
        vehicle=vehicle_type,
        fallback_hfov_deg=hfov_deg,
    )
    warnings = list(cam.warnings)
    n_kept = apply_kept(corners, confirmed)
    missed = sum(1 for c in corners if not c["snapped"] and not c["kept"])  # per-corner detail: the report's "corners"
    if n_kept:
        warnings.append(
            f"{n_kept} of the 4 corners {'was' if n_kept == 1 else 'were'} kept where you clicked, not refined onto "
            "detected paint: each counts half as much as a corner on the paint."
        )
    if missed:
        warnings.append(
            f"{missed} of the 4 corners you placed {'is' if missed == 1 else 'are'} not on a painted lane line. "
            "If your lane has painted lines, move those corners onto them."
        )
    impact_frame = int(round(impact_t_clip * fps))

    # --- the other vehicle (needed first: its boxes are masked out of the ego-motion features)
    dets = merge_fragments(dets)  # a vehicle whose track id changed mid-clip (e.g. car -> truck) is one vehicle
    other = pick_other_track(dets, tap, impact_frame)
    boxes = other_boxes(dets, other)
    # A track that hops to a similar vehicle (crossing paths) is split; near the impact the user confirms which one.
    win_lo = max(0, impact_frame - int(round(2.5 * fps)))
    imgs = {k: cv2.imread(str(frame_paths[k])) for k in boxes if win_lo <= k <= impact_frame and k < len(frame_paths)}

    # Only up to the impact: after contact boxes jump because the vehicles collided (and that motion isn't measured).
    # Like measure_other: strictly before the contact frame, and never a box cut off by the frame edge (its size and
    # centre say nothing about the vehicle).
    def whole(o):
        x1, y1, x2, y2 = o.bbox
        return x1 > 2 and y1 > 2 and x2 < dets.width - 3 and y2 < dets.height - 3

    suspects = swap_suspects(
        {k: o for k, o in boxes.items() if k < impact_frame and whole(o)},
        {k: v for k, v in imgs.items() if v is not None},
    )
    keep = resolve_swaps(boxes, suspects, tap[0] if tap else None, impact_frame, fps)
    swap_note = None
    if len(keep) < len(boxes):
        swap_note = (
            f"The other vehicle's track switched vehicles at frame(s) {', '.join(map(str, suspects))}; only "
            f"frames {keep[0]}-{keep[-1]} (the segment you confirmed) are used."
        )
        boxes = {k: boxes[k] for k in keep}
        warnings.append(swap_note)
    other_cls = Counter(o.cls for o in boxes.values()).most_common(1)[0][0] if boxes else "car"
    # B's type: as the user confirmed it, else suggested from its class and its height measured over its frames.
    b_height, b_aspect, b_boxes = other_size_evidence(boxes, cam, impact_frame, dets.width, dets.height)
    if other_type is not None and other_type_source == "user":
        b_type, b_why, b_source = vehicles.normalize(other_type), "confirmed by the user", "user"
    else:
        b_type, b_why = vehicles.suggest(other_cls, aspect=b_aspect, height_m=b_height)
        b_source = "suggested"
    size_b = vehicles.size(b_type)
    size_a = vehicles.size(vehicle_type)  # the camera vehicle's own type (stated at upload)

    # --- ego-motion: from the original video at its own frame rate when available, else from the analysis frames
    bev = make_bev(cam, lane_lateral_range(cam, width_m, length_m))
    ego_mask: list = []
    hi = (
        ego_from_video(
            video_path,
            src_fps,
            clip_start_s,
            n,
            fps,
            cam,
            bev,
            static_mask,
            dets,
            impact_t_clip,
            progress,
            line_width_m=width_m,
            hood_row=dets.hood_row,
            crop=crop,
            mask_out=ego_mask,
        )
        if video_path is not None and src_fps
        else None
    )
    steps: list[EgoStep] = []
    prev = cv2.cvtColor(cv2.imread(str(frame_paths[0])), cv2.COLOR_BGR2GRAY)
    for i in range(1, n if hi is None else 1):
        cur = cv2.cvtColor(cv2.imread(str(frame_paths[i])), cv2.COLOR_BGR2GRAY)
        m = np.full(prev.shape, 255, np.uint8)
        if static_mask is not None and static_mask.shape == prev.shape:
            m[static_mask > 0] = 0  # the car's own hood/dashboard and overlays never move with the road
        for o in dets.frames[i - 1].objects:
            if o.cls in ("car", "truck", "bus", "motorcycle", "person"):
                x1, y1, x2, y2 = (int(c) for c in o.bbox)
                pad = 10
                shadow = int(0.25 * (y2 - y1))  # the car's shadow on the road, just below its box
                m[max(0, y1 - pad) : y2 + pad + shadow, max(0, x1 - pad) : x2 + pad] = 0
        st = ego_step(prev, cur, cam, bev, m)
        steps.append(st)
        prev = cur
        if i % 5 == 0:
            progress(40 * i / n, f"Working out speeds and positions: your car's motion (frame {i} of {n})")
    if hi is not None:
        poses, ego_good, ego_total = hi
        ego_ok = int(round(ego_good / max(1, ego_total) * (n - 1)))  # reported on the analysis-frame scale
    else:
        jolt = {impact_frame - 2 + k for k in range(5)}  # step i is frame i -> i+1
        frame_steps: list = []
        poses, ego_ok = integrate_ego(steps, fps, skip=jolt, mask_out=frame_steps)
        ego_mask = [bool(frame_steps[0]) if frame_steps else False] + list(frame_steps)
    if TEMPLATES.get(location_type, "straight_multilane") == "straight_multilane":
        poses = remove_yaw_bias(poses, max(2, impact_frame - 3))
    if ego_ok < 0.6 * (n - 1):
        warnings.append(
            f"Your car's motion was measured on only {round(100 * ego_ok / max(1, n - 1))}% of the clip (a smooth "
            "road, or lines running along the lane, give little to follow); the gaps were filled in."
        )

    # Camera car: centre is behind the camera.
    a_meas = [
        poses[i, :2] - CAM_AHEAD_OF_CENTRE_M * np.array([math.cos(poses[i, 2]), math.sin(poses[i, 2])])
        for i in range(n)
    ]
    a_states, a_sig = kalman_smooth(t, a_meas, [0.12] * n, accel_std=2.5)
    a_head = headings(a_states)

    # --- other vehicle: two passes (second uses its estimated heading for the depth push-back)
    progress(55, "Working out speeds and positions: the other vehicle")
    z, sig = measure_other(boxes, cam, poses, n, size_b, None, impact_frame)
    if sum(1 for v in z if v is not None) < 3:
        raise ReconstructionError(
            "The other vehicle wasn't seen clearly on the road in enough frames (at least 3). Tap it on a frame where "
            "it is fully in view."
        )
    b_states, b_sig = kalman_smooth(t, z, sig, accel_std=6.0)
    b_head = headings(b_states)
    z, sig = measure_other(boxes, cam, poses, n, size_b, b_head, impact_frame)
    b_states, b_sig = kalman_smooth(t, z, sig, accel_std=6.0)
    b_head = headings(b_states)
    other_frames = sum(1 for v in z if v is not None)

    # --- a third vehicle in (near) contact at the impact: not supported, refuse rather than guess
    ks = [k for k in range(max(0, impact_frame - 3), impact_frame) if k < n]
    b_ego = [tuple(world_to_ego_xy(poses[k], b_states[k, :2])) for k in ks]
    third: dict[int, list[tuple[float, float]]] = {}
    for k in ks:
        for o in dets.frames[k].objects if k < len(dets.frames) else []:
            if o.cls not in VEHICLE_CLS or o.track in (None, other):
                continue
            x1, y1, x2, y2 = o.bbox
            if x1 <= 2 or x2 >= cam.width - 3 or y2 >= cam.height - 3:
                continue
            e, ok = cam.pix_to_ego(np.array([[(x1 + x2) / 2, y2]]))
            if ok[0]:
                third.setdefault(o.track, []).append((float(e[0, 0]), float(e[0, 1])))
    crowd = near_contact_vehicles(third, b_ego)
    if crowd:
        raise MultiVehicle(
            "Multi-vehicle crashes aren't supported yet: besides the other vehicle, "
            + ", ".join(f"#{c}" for c in crowd)
            + " was in or near contact at the impact."
        )

    # --- impact
    t_imp, gap = find_impact(t, a_states, a_head, b_states, b_head, size_a, size_b, impact_t_clip)
    gap_penalty, gap_warning = impact_consistency(gap)
    if gap_warning:
        warnings.append(gap_warning)
    if abs(t_imp - impact_t_clip) > 0.6:
        warnings.append(
            f"The vehicles' paths meet at {t_imp:.1f} s, but the impact is set at {impact_t_clip:.1f} s. "
            "Check the impact time."
        )

    # --- align to the road template
    template = TEMPLATES.get(location_type, "straight_multilane")
    lanes = lanes_per_dir or default_lanes(location_type)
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
            b_pre = b_xy[b_first : max(b_first + 1, k_imp - 2)]
            east = math.cos(float(np.mean(b_head[b_first : max(b_first + 1, k_imp - 2)]))) > 0
            shift[1] = -(float(np.mean(b_pre[:, 1])) + (lw / 2 if east else -lw / 2))
        elif rel == "opposite":
            shift[1] = -(float(a_nose_imp[1]) + 0.7 * lw)
        else:
            shift[1] = -(float(a_nose_imp[1]) + 30.0)
    a_xy, b_xy = a_xy + shift, b_xy + shift
    a_nose_imp = a_nose_imp + shift
    # The calibrated lane's left line, if the user says it is the centre line: in the frame-0 world it runs along
    # y at x = -foot_x (the rectangle's x = 0 edge relative to the camera's ground point); rotate and shift it like
    # the tracks.
    centre_x = None
    if left_line == "centre":
        centre_x = float((Rm @ np.array([0.0 - cam.foot[0], float(a_states[0, 1])]))[0] + shift[0])

    # --- signal state
    lights = signal_timeline(dets, cam)
    known = [s for s in lights if s != "unknown"]
    signals: list[dict] = []
    inferred: list[str] = []
    if template == "intersection_signal_4way":
        a_app = approach_of(float(a_head[0]))
        b_app = approach_of(float(b_head[min(b_first, k_imp)]))
        sa_l, sb_l, seen_b = attribute_lights(lights, list(a_head[: len(lights)]), a_app, b_app)
        a_states_seg = segments(sa_l, t)
        signals.append({"id": "SA", "pos": list(signal_pos(a_app, half)), "faces": "A", "states": a_states_seg})
        b_seg = segments(sb_l, t)
        signals.append({"id": "SB", "pos": list(signal_pos(b_app, half)), "faces": "B", "states": b_seg})
        if not seen_b:
            inferred.append("SB")
        if not known:
            warnings.append("No traffic light colour could be read in the clip, so the signal is treated as unknown.")

    # --- sample types: measured (a detection / own-motion reading), interpolated (a gap <= 0.3 s between
    # measurements) or assumed (everything else). Facts may only use the first two.
    b_meas = [z[i] is not None for i in range(n)]
    a_meas = [bool(ego_mask[i]) if i < len(ego_mask) else False for i in range(n)]
    # The boundary is the impact the user confirmed (a measured event), not the footprint-contact time.
    a_kind, b_kind = sample_kinds(a_meas, fps, contact=impact_frame), sample_kinds(b_meas, fps, contact=impact_frame)
    # Before the other vehicle is first seen: a lane-following prior (its first measured lateral position, heading
    # along the road, its measured along-road speed). The Kalman back-extrapolation ran its crossing motion back in
    # time and drew a diagonal from off the road straight at the camera car.
    fb = next((i for i in range(n) if b_meas[i]), None)
    if fb is not None and fb > 0:
        b_xy, b_v, b_head = lane_prior(b_xy, b_v, b_head, t, fb, b_meas, fps)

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

    # --- lane-relative position from the paint (pipeline/lanepos.py): free of the calibration's scale error
    lane_a, lane_b = lane_series(frame_paths, boxes, dets.hood_row, min(impact_frame, n - 1), fps)

    # --- resample to 30 Hz for a smooth replay
    def track(xy, v, hd, sg, kinds, lane=None) -> list[dict]:
        out_fps = 30
        tt = np.arange(0, t[-1] + 1e-9, 1 / out_fps)
        cs = [PchipInterpolator(t, xy[:, 0]), PchipInterpolator(t, xy[:, 1])]  # no overshoot between samples
        sp = np.hypot(v[:, 0], v[:, 1])
        return [
            {
                "t": round(float(q), 4),
                "x": round(float(cs[0](q)), 3),
                "y": round(float(cs[1](q)), 3),
                "heading": round(float(np.interp(q, t, hd)), 4),
                "speed": round(float(max(0.0, np.interp(q, t, sp))), 3),
                "sigma": round(float(np.interp(q, t, sg)), 3),
                "kind": kind_at(kinds, q),
                **({"lane": lv} if lane is not None and (lv := lane_at(lane, q)) is not None else {}),
            }
            for q in tt
        ]

    def lane_at(lane, q: float) -> float | None:
        """Linear between the two neighbouring frames, only if both have a lane position."""
        f0 = int(math.floor(q * fps + 1e-6))
        f1 = min(f0 + 1, n - 1)
        if f0 >= n or not (np.isfinite(lane[f0]) and np.isfinite(lane[f1])):
            return None
        w = q * fps - f0
        return round(float(lane[f0] * (1 - w) + lane[f1] * w), 3)

    def kind_at(kinds, q: float) -> str:
        if q > t[min(k_imp, impact_frame)] + 1e-6:
            return "assumed"  # the post-impact slide is a model
        f0 = int(math.floor(q * fps + 1e-6))
        if abs(q - f0 / fps) < 1e-6:
            return kinds[f0]
        f1 = min(n - 1, f0 + 1)
        return "interpolated" if kinds[f0] != "assumed" and kinds[f1] != "assumed" else "assumed"

    closing = float(np.linalg.norm(a_v[max(0, k_imp - 1)] - b_v[max(0, k_imp - 1)]))
    # Classify on the half-second before contact (one sample's heading is noisy, and contact frames are jolted).
    w0 = max(0, k_imp - int(round(0.5 * fps)))

    def circ(h: np.ndarray) -> float:
        return float(math.atan2(np.sin(h).mean(), np.cos(h).mean()))

    kind, contact = classify_impact(
        circ(a_head[w0 : k_imp + 1]), circ(b_head[w0 : k_imp + 1]), a_xy[max(w0, k_imp - 1)], b_xy[max(w0, k_imp - 1)]
    )
    # --- presentation only (3D replay): every other tracked road user, and the vehicles' paint colours
    frame_cache: dict[int, np.ndarray | None] = {}

    def frame_image(i: int):
        if i not in frame_cache:
            frame_cache[i] = cv2.imread(str(frame_paths[i]), cv2.IMREAD_COLOR) if 0 <= i < n else None
        return frame_cache[i]

    def to_scene(states: np.ndarray, head: np.ndarray):
        return states[:, :2] @ Rm.T + shift, states[:, 2:] @ Rm.T, head + rot

    others = other_road_users(
        dets, cam, poses, t, fps, {other}, impact_frame, to_scene, a_head - rot, frame_image
    )
    b_paint = sample_paint(frame_image, boxes)

    scene = {
        "case_id": case_id,
        "evidence_sha256": sha,
        "fps": 30,
        "duration_s": round(float(t[-1]), 3),
        "clip_offset_s": round(float(clip_start_s), 3),
        "road": {
            "template": template,
            "lanes_per_dir": lanes,
            "lane_width_m": round(lw, 3),
            "stop_line_offset_m": 7.5,
            "centre_line_x": None if centre_x is None else round(centre_x, 3),
        },
        "signals": signals,
        "vehicles": [
            {
                "id": "A",
                "type": vehicles.normalize(vehicle_type),
                "size": list(size_a),
                "color": COLORS["A"],
                "paint": None,  # the camera car is never in its own video
                "track": track(a_xy, a_v, a_head, a_sig, a_kind, lane_a),
            },
            {
                "id": "B",
                "type": b_type,
                "size": list(size_b),
                "color": COLORS["B"],
                "paint": b_paint,
                "track": track(b_xy, b_v, b_head, b_sig, b_kind, lane_b),
            },
        ],
        "impact": {
            "t": round(t_imp, 3),
            "pos": [round(float(a_nose_imp[0]), 3), round(float(a_nose_imp[1]), 3)],
            "type": kind,
            "closing_speed": round(closing, 2),
            "contact": contact,
        },
        "others": others,
    }

    # Physically implausible samples (faster than the type can go, accelerating or braking harder than it can, or
    # jumping between samples): marked "unreliable", never used in a fact, and they lower the confidence.
    implausible: dict[str, dict] = {}
    for veh in scene["vehicles"]:
        veh["track"], info = mark_unreliable(veh["track"], vehicles.get(veh["type"]), t_imp)
        if info["count"]:
            implausible[veh["id"]] = info
            lo_t, hi_t = info["t_range"]
            label = vehicles.get(veh["type"]).label.lower()
            warnings.append(
                f"{veh['id']}'s reconstructed motion is physically implausible for a {label} at "
                f"{lo_t:.1f}-{hi_t:.1f} s ({info['reason']}; up to {info['max_speed_mph']:.0f} mph). Those moments are "
                "marked unreliable and not used for any finding; the calibration or the vehicle's detection is "
                "probably off there."
            )

    for o in scene["others"]:  # display only: an implausible other road user is drawn as unreliable, never as measured
        if o["type"] in vehicles.TYPES:
            o["track"], _ = mark_unreliable(o["track"], vehicles.get(o["type"]), t_imp)

    a_sp = np.hypot(a_states[:, 2], a_states[:, 3])
    lens = lens_sensitivity(
        points, width_m, dets.width, dets.height, hfov_deg, float(np.median(a_sp[: max(1, k_imp - 3)])), length_assumed
    )
    if lens["depends_on_lens"]:
        warnings.append(
            "Your lane has no dashes to measure, so distances along the road (and speeds) rest on an assumed "
            f"{hfov_deg:.0f}° lens angle. " + lens["text"] + " Positions across the road are unaffected."
        )
    conf = 0.9
    conf -= 0.15 if cam.focal_source == "assumed" else 0
    conf -= lens["penalty"]
    h_lo, h_hi = vehicles.camera_height_range(vehicle_type)
    conf -= 0.25 if cam.cam_height is None or not h_lo < cam.cam_height < h_hi else 0
    conf -= 0.1 if cam.height_edge else 0
    conf -= 0.2 * max(0.0, 1 - ego_ok / max(1, n - 1) / 0.8)
    conf -= gap_penalty
    conf -= 0.1 if other_frames < 10 else 0
    conf -= paint_penalty(n_snapped, n_kept)
    conf -= IMPLAUSIBLE_PENALTY * len(implausible)
    report = {
        "evidence_sha256": sha,
        "other_track": other,
        "other_cls": other_cls,
        "focal_px": round(cam.f, 1),
        "focal_source": cam.focal_source,
        "camera_height_m": None if cam.cam_height is None else round(cam.cam_height, 2),
        "ego_frames_ok": ego_ok,
        "ego_frames_total": n - 1,
        "other_frames": other_frames,
        "signal_source": "detected" if known else "none",
        "signals_inferred": inferred,
        "confidence": round(float(np.clip(conf, 0.3, 0.95)), 2),
        "warnings": warnings,
        "corners_snapped": n_snapped,
        "corners_kept": n_kept,
        "impact_gap_m": round(float(gap), 2),
        "corners": corners,
        "calibration_source": calibration_source(corners_source, n_snapped, n_kept),
        "lens_sensitivity": lens,
        "samples": {
            who: {k: kinds[: k_imp + 1].count(k) for k in ("measured", "interpolated", "assumed")}
            for who, kinds in (("A", a_kind), ("B", b_kind))
        },
        "implausible": implausible,
        "other_type": {
            "id": b_type,
            "source": b_source,
            "why": b_why,
            "cls": other_cls,
            "height_m": None if b_height is None else round(b_height, 2),
            "aspect": None if b_aspect is None else round(b_aspect, 2),
            "boxes": b_boxes,
        },
    }
    progress(95, "Rebuilding the scene")
    return Reconstruction(scene=scene, report=report, light_states=lights, other_track=other)
