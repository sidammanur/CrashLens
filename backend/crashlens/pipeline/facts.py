"""Fact extraction (plan Step 4.1): reconstructed scene -> facts.json for the fault engine.

Every fact is one measured statement with a confidence and the frames it came from. Facts only describe what
the tracks and the detected light show; the rules in fault/rules.yaml decide what they mean legally.

Scene coordinates are template-aligned (intersection centre at the origin), so stop lines sit at
`stop_line_offset_m` before the centre on each approach.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from .. import vehicles
from ..fault import error_model as em
from ..schemas import Actor, CaseMeta, Fact

MPH = 2.23694
G = 9.81
T_REACT = 1.5  # perception-reaction time, s (engineering standard)
MU = {"dry": 0.7, "wet": 0.4}
BRAKE_DECEL = 3.0  # m/s^2: a firm brake
OBSERVED_SIGMA = 0.6  # m: less certain samples are extrapolated or far away (depth error grows with distance squared)


def _arr(track: list[dict], key: str) -> np.ndarray:
    return np.array([p[key] for p in track], dtype=float)


class Tracks:
    def __init__(self, scene: dict):
        self.scene = scene
        self.v = {v["id"]: v for v in scene["vehicles"]}
        self.t = _arr(self.v["A"]["track"], "t")
        self.fps = scene["fps"]
        self.t_imp = float(scene["impact"]["t"])
        self.k_imp = int(np.argmin(np.abs(self.t - self.t_imp)))

    def get(self, actor: Actor, key: str) -> np.ndarray:
        return _arr(self.v[actor]["track"], key)

    def measured_span(self, actor: Actor) -> tuple[int, int] | None:
        """(first, last) sample indices a fact may anchor on before the impact: the first measured / short-gap sample
        and the last one, which must be within 0.3 s of the impact. None if there is no such span."""
        ok = np.nonzero(self.usable(actor)[: self.k_imp + 1])[0]
        if len(ok) == 0 or self.t_imp - float(self.get(actor, "t")[ok[-1]]) > 0.3 + 1e-6:
            return None
        return int(ok[0]), int(ok[-1])

    def usable(self, actor: Actor) -> np.ndarray:
        """Samples a fact may use: measured, or interpolated across a short gap (scenes without sample types:
        all of them). Never assumed or physically implausible ("unreliable")."""
        return np.array([p.get("kind") in (None, "measured", "interpolated") for p in self.v[actor]["track"]])

    def kinds(self, actor: Actor, t0: float, t1: float) -> dict[str, int]:
        t = self.get(actor, "t")
        sel = [p.get("kind") or "measured" for p, tt in zip(self.v[actor]["track"], t) if t0 - 1e-9 <= tt <= t1 + 1e-9]
        return {k: sel.count(k) for k in ("measured", "interpolated", "assumed", "unreliable")}

    def at(self, actor: Actor, key: str, t: float) -> float:
        return float(np.interp(t, self.get(actor, "t"), self.get(actor, key)))

    def span(self, t0: float, t1: float) -> dict:
        """Evidence for a fact over [t0, t1]: up to 12 frames to show, and the whole window (which the measured-only
        check uses; the frame list is capped)."""
        return {"frames": self.frames(t0, t1), "window_s": [round(max(0.0, t0), 2), round(t1, 2)]}

    def frames(self, t0: float, t1: float, clip_fps: int = 10) -> list[int]:
        """Extracted-frame indices covering [t0, t1] (the evidence a fact rests on)."""
        a, b = int(math.floor(max(0.0, t0) * clip_fps)), int(math.ceil(max(0.0, t1) * clip_fps))
        return list(range(a, b + 1))[:12]


def track_confidence(tr: Tracks, actor: Actor, t0: float, t1: float, base: float) -> float:
    """Confidence from the position uncertainty over the window: 1 sigma of 0.3 m -> ~base, 2 m -> much lower."""
    t, s = tr.get(actor, "t"), tr.get(actor, "sigma")
    m = (t >= t0) & (t <= t1)
    sig = float(np.mean(s[m])) if m.any() else float(np.mean(s))
    return round(float(np.clip(base * (1.0 - 0.12 * max(0.0, sig - 0.3)), 0.3, 0.95)), 2)


def approach(h: float) -> str:
    if abs(math.sin(h)) > abs(math.cos(h)):
        return "N" if math.sin(h) > 0 else "S"
    return "E" if math.cos(h) > 0 else "W"


def stop_line_crossing(tr: Tracks, actor: Actor, off: float) -> float | None:
    """Time the vehicle's front bumper crosses its approach's stop line (before the impact), else None."""
    t, x, y, h = tr.get(actor, "t"), tr.get(actor, "x"), tr.get(actor, "y"), tr.get(actor, "heading")
    length = tr.v[actor]["size"][0]
    app = approach(float(h[0]))
    nose_x, nose_y = x + np.cos(h) * length / 2, y + np.sin(h) * length / 2
    coord = {"N": nose_y + off, "S": -(nose_y - off), "E": nose_x + off, "W": -(nose_x - off)}[app]
    for i in range(1, tr.k_imp + 1):
        if coord[i - 1] < 0 <= coord[i]:
            k = -coord[i - 1] / (coord[i] - coord[i - 1])
            return float(t[i - 1] + k * (t[i] - t[i - 1]))
    return None


def state_at(states: Sequence[dict], t: float) -> str:
    cur = states[0]["s"] if states else "unknown"
    for p in states:
        if p["t"] <= t + 1e-9:
            cur = p["s"]
    return cur


def state_near(states: Sequence[dict], t: float, reach: float = 2.0) -> tuple[str, float]:
    """State at t; if unknown there, the nearest known state within `reach` seconds (signal phases last much
    longer than that). Returns (state, distance in seconds to the reading used)."""
    s = state_at(states, t)
    if s != "unknown":
        return s, 0.0
    best = ("unknown", float("inf"))
    for i, p in enumerate(states):
        if p["s"] == "unknown":
            continue
        start = p["t"]
        end = states[i + 1]["t"] if i + 1 < len(states) else float("inf")
        d = 0.0 if start <= t <= end else min(abs(t - start), abs(t - end))
        if d < best[1]:
            best = (p["s"], d)
    return best if best[1] <= reach else ("unknown", float("inf"))


def heading_change(tr: Tracks, actor: Actor) -> tuple[float, float | None]:
    """Signed heading change (deg, + = left) from the start to the impact, and when the turn began (> 10 deg)."""
    h = np.unwrap(tr.get(actor, "heading"))
    t = tr.get(actor, "t")
    span = tr.measured_span(actor)  # never from an assumed start or a prediction past the last measurement
    if span is None:
        return 0.0, None
    i0, k = span
    total = math.degrees(h[k] - h[i0])
    start = next((float(t[i]) for i in range(i0, k + 1) if abs(math.degrees(h[i] - h[i0])) > 10), None)
    return total, start


MIN_LINE_SIGMA_M = 0.3  # lateral sigma floor when judging a footprint against the centre line
LANE_SMOOTH_S = 0.5  # rolling median over the lane-relative position (rejects single-frame wrong line picks)
LANE_MAX_ABS = 4.0  # lanes: further out is a wrong line pick, not a position
LANE_MIN_COVER = 0.5  # the share of a window's samples that need a lane position to use the paint
WORLD_LANE_FACTOR = 0.7  # assumption: lane facts from world coordinates carry the calibration's bias; lower confidence


def lane_entry_margin(tr: "Tracks", scene: dict, meta, changer: Actor, other_: Actor, follower: Actor) -> dict:
    """Causation for a lane change before a rear-end (owner's fix): the changer must have entered the follower's lane
    (its footprint fully inside) less than the follower's required avoidance time before the impact: perception-
    reaction plus stopping time at the follower's measured speed (could_avoid's physics). Returns entry_margin_s =
    required time - (impact - entry) with its sigma (from the lateral position error over the crossing speed, and
    the speed error), or entry_note only when it can't be established from measured samples (the rule then can't
    fire). A follower that changes lanes behind the car ahead: the car ahead could not avoid it (always causal)."""
    if changer == follower:
        return {"entry_margin_s": 99.0, "entry_margin_s_sigma": 0.0,
                "entry_note": "the lane changer is the follower: the car ahead could not avoid it"}  # fmt: skip
    t, use = tr.get(changer, "t"), tr.usable(changer)
    lw = float(scene["road"]["lane_width_m"])
    w_c = float(tr.v[changer]["size"][1])
    lv_c, lv_f = lane_of(tr, changer), lane_of(tr, other_)
    fx, fy, fh = tr.get(other_, "x"), tr.get(other_, "y"), tr.get(other_, "heading")
    cx, cy = tr.get(changer, "x"), tr.get(changer, "y")
    lat = -(cx - fx) * np.sin(fh) + (cy - fy) * np.cos(fh)  # changer across the follower's path, m
    k_imp = tr.k_imp
    idx = [i for i in range(k_imp + 1) if use[i]]
    if not idx:
        return {"entry_note": "no measured samples of the lane changer"}

    def offset(i: int) -> float:
        """The changer's centre across the other car's lane, from that lane's centre (m, positive to the right: the
        paint's lane coordinate grows rightward; `lat` is positive to the left, hence its minus)."""
        if np.isfinite(lv_c[i]) and np.isfinite(lv_f[i]) and em.lane_sigma(5.0) is not None:
            return float((lv_c[i] - (math.floor(lv_f[i]) + 0.5)) * lw)
        return -float(lat[i])

    half = (lw - w_c) / 2  # fully inside: the whole footprint between the lane's lines
    offs = [offset(i) for i in idx]
    if abs(offs[0]) <= half:
        return {"entry_note": "already in the lane when first measured: established, not a cut-in within view"}
    side0 = math.copysign(1.0, offs[0])  # the side the changer came from
    # each measured sample: still on its own side, fully inside the other car's lane, or beyond its far edge
    out = [abs(o) > half and math.copysign(1.0, o) == side0 for o in offs]
    ins = [abs(o) <= half for o in offs]
    # An entry is a measured sample fully inside, straight after one on the changer's own side. After it, being past
    # the far edge doesn't undo it (close to the camera the reconstruction can overshoot sideways), but going back to
    # its own side does, and a jump from its own side straight past the far edge (never measured inside) is no entry:
    # under noise that charged the car ahead in rear-ends.
    entries = [j for j in range(1, len(idx)) if ins[j] and out[j - 1]]
    if not entries or any(out[j] for j in range(entries[-1], len(idx))):
        return {"entry_note": "never measured fully inside the other car's lane (or went back to its own side)"}
    i_e = idx[entries[-1]]
    t_e = float(t[i_e])
    r = max(5.0, _range(tr, changer, t_e))
    lat_sig = (em.lane_sigma(r) or 0.0) * lw if np.isfinite(lv_c[i_e]) and em.lane_sigma(r) else em.lat_sigma(r)
    lat_speed = abs(float(np.gradient(lat, t)[i_e]))
    sig_te = lat_sig / max(0.1, lat_speed)
    vt = vehicles.get(tr.v[other_].get("type"))
    a_eff = min(vt.brake_decel_g[2], MU.get(getattr(meta, "surface", None) or "dry", 0.7)) * G
    v_f = tr.at(other_, "speed", t_e)
    t_req = T_REACT + v_f / a_eff
    sig_req = _speed_sigma(other_, v_f) / a_eff
    return {
        "entry_before_impact_s": round(tr.t_imp - t_e, 2),
        "required_avoidance_s": round(t_req, 2),
        "entry_margin_s": round(t_req - (tr.t_imp - t_e), 2),
        "entry_margin_s_sigma": round(math.hypot(sig_te, sig_req), 2),
    }


def _nanmed(a: np.ndarray) -> float | None:
    a = a[np.isfinite(a)]
    return float(np.median(a)) if a.size else None


def lane_of(tr: "Tracks", actor: Actor) -> np.ndarray:
    """The actor's lane-relative position (lanes, scene `lane`), on usable samples, rolling-median filtered; NaN where
    there is none."""
    raw = np.array([np.nan if p.get("lane") is None else float(p["lane"]) for p in tr.v[actor]["track"]], float)
    raw[~tr.usable(actor)] = np.nan
    raw[np.abs(raw) > LANE_MAX_ABS] = np.nan
    t = tr.get(actor, "t")
    dt = float(np.median(np.diff(t))) if len(t) > 1 else 0.1
    half = max(1, int(round(LANE_SMOOTH_S / dt / 2)))
    out = np.full_like(raw, np.nan)
    for i in range(len(raw)):
        seg = raw[max(0, i - half) : i + half + 1]
        if np.isfinite(raw[i]) and np.isfinite(seg).sum() >= 3:
            out[i] = np.nanmedian(seg)
    return out


CAM_AHEAD_M = 0.9  # the dashcam sits this far ahead of the camera car's centre


def _range(tr: Tracks, actor: Actor, t: float) -> float:
    """Distance from the camera car's camera to `actor` at t (0 for the camera car itself)."""
    if actor == "A":
        return 0.0
    ax, ay, ah = (tr.at("A", k, t) for k in ("x", "y", "heading"))
    bx, by = tr.at(actor, "x", t), tr.at(actor, "y", t)
    return math.hypot(bx - ax - CAM_AHEAD_M * math.cos(ah), by - ay - CAM_AHEAD_M * math.sin(ah))


def _speed_sigma(actor: Actor, v: float) -> float:
    """1-sigma of a measured speed (m/s), from the measured error model (crashlens/fault/error_model.py)."""
    return em.ego_speed_sigma(v) if actor == "A" else em.other_speed_sigma()


def _dist_sigma(tr: Tracks, actor: Actor, t: float, d: float) -> float:
    """1-sigma of a distance `d` (m) measured along `actor`'s path at t: the camera car's distances scale with the
    calibration (relative error); another vehicle's position carries the along-road error at its range."""
    return abs(d) * em.MODEL["ego_speed_rel_total"] if actor == "A" else em.along_sigma(_range(tr, actor, t))


def _lat_change_sigma(tr: Tracks, actor: Actor, t: float, seconds: float) -> float:
    """1-sigma of `actor`'s across-road displacement over `seconds` (the camera car: the nearest band)."""
    return em.lat_change_sigma(max(5.0, _range(tr, actor, t)), seconds)


def footprint_crossed(tr: Tracks, actor: Actor, i0: int, k: int, h0: float) -> bool:
    """Whether the vehicle started with its centre in its own half (lateral < 0 relative to its approach heading h0,
    road centre through the origin) and its footprint later reached past the centre line by at least one lateral
    sigma, judged on usable (measured / short-gap) samples in [i0, k] only."""
    x, y, h, s = (tr.get(actor, q) for q in ("x", "y", "heading", "sigma"))
    L, W = tr.v[actor]["size"][:2]
    lat = -x * math.sin(h0) + y * math.cos(h0)
    if not lat[i0] < 0:
        return False
    use = tr.usable(actor)
    for i in range(i0, k + 1):
        d = float(h[i]) - h0
        reach = float(lat[i]) + abs(math.sin(d)) * L / 2 + abs(math.cos(d)) * W / 2
        if use[i] and reach >= max(float(s[i]), MIN_LINE_SIGMA_M):
            return True
    return False


def left_turn(tr: Tracks, actor: Actor, other: Actor, lane_w: float) -> tuple[float, float] | None:
    """(heading change deg, turn start time) if `actor` turned left before the impact, else None.

    A full turn shows as > 45° of heading change. But the crash usually interrupts the turn, so an oncoming
    vehicle (opposite approach) that veers left across the other's path is also a left turn once it has
    turned at least 12° and moved more than half a lane to its left."""
    total, t_turn = heading_change(tr, actor)
    span0 = tr.measured_span(actor)
    if span0 is None:
        return None
    t_a, t_b = float(tr.get(actor, "t")[span0[0]]), float(tr.get(actor, "t")[span0[1]])
    sig_lat = _lat_change_sigma(tr, actor, t_b, max(0.1, t_b - t_a))
    travel = max(1.0, float(np.sum(np.hypot(np.diff(tr.get(actor, "x")[span0[0] : span0[1] + 1]),
                                            np.diff(tr.get(actor, "y")[span0[0] : span0[1] + 1])))))  # fmt: skip
    sig_h = math.degrees(math.atan2(sig_lat, travel))  # heading error from the across-road error over the path
    if total - 2 * sig_h > 45 and t_turn is not None:  # a full turn, by 2 sigma
        return total, t_turn
    span, ospan = tr.measured_span(actor), tr.measured_span(other)
    if span is None or ospan is None:
        return None
    i0, k = span  # first and last measured (or short-gap) samples: nothing assumed decides a turn
    h0, ho = float(tr.get(actor, "heading")[i0]), float(tr.get(other, "heading")[ospan[0]])
    opposite = abs((ho - h0 + math.pi) % (2 * math.pi) - math.pi) > math.radians(135)
    if not opposite or total < 12:
        return None
    t, x, y = tr.get(actor, "t"), tr.get(actor, "x"), tr.get(actor, "y")
    left = -(x[i0 : k + 1] - x[i0]) * math.sin(h0) + (y[i0 : k + 1] - y[i0]) * math.cos(h0)  # displacement to its left
    if float(left[-1]) - 2 * sig_lat < 0.5 * lane_w:  # moved more than half a lane left, by 2 sigma
        return None
    # A left turn across traffic crosses the road's centre line (template coords: the road through the origin
    # along the vehicle's approach). Drift within its own half of the road is not a turn. Crossing means any part
    # of the footprint (as in the centre-line rule), past the line by at least its lateral sigma (floored like that
    # rule), on a measured or short-gap sample.
    if not footprint_crossed(tr, actor, i0, k, h0):
        return None
    start = next((float(t[i0 + j]) for j in range(len(left)) if left[j] > 0.3), t_turn)
    return total, (start if start is not None else float(t[k]))


def pre_impact_speed_mph(tr: "Tracks", actor: Actor) -> tuple[float, float, float | None]:
    """(t0, t1, mean speed in mph) over the 2 s before impact, excluding the last 0.3 s, on samples with sigma under
    OBSERVED_SIGMA that are not physically implausible ("unreliable"); None for the speed if fewer than 3 such
    samples."""
    t0, t1 = max(0.0, tr.t_imp - 2.0), max(0.0, tr.t_imp - 0.3)
    t, sp, sg = tr.get(actor, "t"), tr.get(actor, "speed"), tr.get(actor, "sigma")
    reliable = np.array([p.get("kind") != "unreliable" for p in tr.v[actor]["track"]])
    m = (t >= t0) & (t <= t1) & (sg < OBSERVED_SIGMA) & reliable
    return t0, t1, (float(np.mean(sp[m])) * MPH if m.sum() >= 3 else None)


def stop_distance(v: float, surface: str | None, decel_g: float | None = None) -> float:
    """Reaction + braking distance. decel_g: the vehicle's braking (vehicle_types.yaml), capped by the road's
    friction; None: the road's friction alone (the default before vehicle types)."""
    mu = MU.get(surface or "dry", 0.7)
    a = mu if decel_g is None else min(decel_g, mu)
    return v * T_REACT + v * v / (2 * a * G)


BRAKE_RANGE_FACTOR = 0.6  # could_avoid's answer flips within the vehicle's braking range: it rests on an assumption


class _Ids:
    def __init__(self) -> None:
        self.n = 0

    def __call__(self) -> str:
        self.n += 1
        return f"F{self.n}"


MIN_USABLE = 1.0  # every sample a fact uses must be measured or short-gap (never assumed)


def only_measured(facts: list[Fact], tr: "Tracks") -> list[Fact]:
    """Drop facts that rest on assumed samples (outside the measured span, long gaps, the post-impact model) and
    stamp every kept fact with its window and the sample types in it. A speed read from the dashcam's own overlay
    doesn't come from the track and is kept as is."""
    out = []
    for f in facts:
        if f.evidence.get("method", "").startswith("dashcam's burned-in"):
            out.append(f)
            continue
        fr = f.evidence.get("frames") or []
        win = f.evidence.get("window_s")
        if not fr and not win:
            out.append(f)
            continue
        # The contact itself is never measured (the camera is jolted, boxes merge): judge the window up to the actor's
        # last usable sample before contact when that is within 0.3 s of it; a longer unmeasured stretch counts.
        # The whole window, never the capped frame list.
        t0, t1 = (float(win[0]), float(win[1])) if win else (min(fr) / 10, max(fr) / 10)
        tt, ok = tr.get(f.actor, "t"), tr.usable(f.actor)
        last = tt[ok & (tt <= tr.t_imp + 1e-9)]
        if len(last) and tr.t_imp - last[-1] <= 0.3 + 1e-6:
            t1 = min(t1, float(last[-1]))
        k = tr.kinds(f.actor, t0, t1)
        total = sum(k.values())
        if total and (k["measured"] + k["interpolated"]) / total < MIN_USABLE:
            continue
        ev = {**f.evidence, "window_s": win or [round(t0, 2), round(t1, 2)], "samples": f.evidence.get("samples", k)}
        out.append(f.model_copy(update={"evidence": ev}))
    return out


OVER_LINE_M = 0.3  # a footprint this far over the centre line counts as over (a wheel across the line)
# Exceptions in § 545.051 lower the confidence instead of being ignored. Passing ((a)(1), § 545.053) and an
# obstruction ((a)(2)) can't be seen when only the two vehicles involved are reconstructed: a fixed discount, and
# the user can raise either through a dispute. A left turn into a driveway or alley ((c)(3)) is assessed from the
# vehicle's own heading. (a)(3)/(a)(4) are excluded by the user marking a centre line between opposing traffic.
EXC_PASSING_NOT_ASSESSED = 0.85
EXC_OBSTRUCTION_NOT_ASSESSED = 0.9
EXC_LEFT_TURN_POSSIBLE = 0.5


def used_kinds(track: list[dict], used: np.ndarray) -> dict[str, int]:
    """Sample types of exactly the samples a fact used."""
    sel = [p.get("kind") or "measured" for p, u in zip(track, used) if u]
    return {k: sel.count(k) for k in ("measured", "interpolated", "assumed", "unreliable")}


def left_of_center_facts(scene: dict, tr: "Tracks", nid, centre: float, base: float) -> list[Fact]:
    """Per vehicle: how far its footprint reached into the opposing half, for how long, and at the impact."""
    out = []
    t_imp = tr.t_imp
    for veh in scene["vehicles"]:
        actor = veh["id"]
        L, W = veh["size"]
        t, x, h, sg = tr.get(actor, "t"), tr.get(actor, "x"), tr.get(actor, "heading"), tr.get(actor, "sigma")
        win = (t >= t_imp - 3.0) & (t <= t_imp) & tr.usable(actor)  # never assumed samples
        if win.sum() < 3:
            continue
        north = float(np.mean(np.sin(h[win]))) > 0  # direction of travel along the road axis
        half_x = np.abs(np.cos(h)) * L / 2 + np.abs(np.sin(h)) * W / 2  # lateral half-extent of the footprint
        over = (centre - (x - half_x)) if north else ((x + half_x) - centre)  # metres into the opposing half
        k = int(np.nonzero(win)[0][-1])  # the last usable sample before the impact
        sig_over = max(float(sg[k]), em.lat_sigma(_range(tr, actor, float(t[k]))))
        basis = "world coordinates (no lane paint)"
        # From the paint where it is visible: the centre line is the camera car's lane's left line (lane 0), so the
        # footprint's reach past it is a ratio of pixel distances on the image row, free of the calibration's scale.
        lv, lsig = lane_of(tr, actor), em.lane_sigma(max(5.0, _range(tr, actor, float(t[k]))))
        fin = np.isfinite(lv) & win
        if lsig is not None and fin.sum() >= LANE_MIN_COVER * win.sum() and np.isfinite(lv[k]):
            lw_c = float(scene["road"]["lane_width_m"])
            over_l = (half_x - lv * lw_c) if north else (lv * lw_c + half_x)
            over = np.interp(t, t[fin], over_l[fin])
            sig_over, basis = lsig * lw_c, "lane paint"
        at_impact = t_imp - float(t[k]) <= 0.3 + 1e-6  # only then does it say where the vehicle was at the impact
        dt = float(np.median(np.diff(t))) if len(t) > 1 else 0.1
        sig = max(sig_over if basis == "lane paint" else float(sg[k]), MIN_LINE_SIGMA_M)
        p_over = 0.5 * (1 + math.erf(float(over[k]) / (sig * math.sqrt(2))))  # chance the footprint really was over
        hw = np.unwrap(h[win])
        turned_left = float(hw[-1] - hw[0]) > math.radians(25)  # counter-clockwise = to the driver's left
        factor = (
            EXC_PASSING_NOT_ASSESSED * EXC_OBSTRUCTION_NOT_ASSESSED * (EXC_LEFT_TURN_POSSIBLE if turned_left else 1.0)
        )
        exceptions = {
            "passing (§ 545.051(a)(1), § 545.053)": "not assessed: only the two vehicles involved are reconstructed",
            "obstruction (§ 545.051(a)(2))": "not assessed: only the two vehicles involved are reconstructed; the "
            "statute "
            "still requires yielding to a vehicle that is an immediate hazard",
            "left turn into an alley, private road or driveway (§ 545.051(c)(3))": "possible: the vehicle turned "
            "left before the impact"
            if turned_left
            else "excluded: no left turn",
            "three marked lanes or one-way roadway (§ 545.051(a)(3)-(4))": "excluded: the user marked a center line "
            "between opposing traffic",
        }
        ts = [i for i in np.nonzero(win)[0][:: max(1, int(round(0.5 / dt)))]]
        out.append(
            Fact(
                id=nid(),
                actor=actor,
                type="left_of_center",
                t=round(float(t_imp), 2),
                value={
                    "over_at_impact": bool(at_impact and over[k] > OVER_LINE_M),
                    "over_at_impact_m": round(float(over[k]), 2),
                    "measured_at_s": round(float(t[k]), 2),
                    "max_over_m": round(float(over[win].max()), 2),
                    "over_duration_s": round(float((over[win] > OVER_LINE_M).sum()) * dt, 1),
                    "direction": "same as the camera car" if north else "opposite to the camera car",
                    "lateral_sigma_m": round(float(sg[k]), 2),
                    # the larger of the track's own sigma and the measured across-road error at its range
                    "over_at_impact_m_sigma": round(sig_over, 2),
                    "basis": basis,
                    "exceptions": exceptions,
                    "timeline": [[round(float(t[i]), 2), round(float(over[i]), 2)] for i in ts],
                },
                confidence=round(
                    float(np.clip(track_confidence(tr, actor, t_imp - 3.0, t_imp, base) * p_over * factor, 0, 1)), 3
                ),
                evidence={
                    **tr.span(float(t[win][0]), float(t[k])),
                    "method": f"footprint's lateral reach past the user-confirmed center line; measured or short-gap "
                    f"samples only, the last at {t[k]:.2f} s ({t_imp - t[k]:.2f} s before the impact)",
                    "window_s": [round(float(t[win][0]), 2), round(float(t[k]), 2)],
                    "samples": used_kinds(veh["track"], win),
                },
            )
        )
    return out


# Semi with trailer: modelled as ONE rectangle (tractor + trailer). In a turn the trailer swings and doesn't follow
# the tractor's path, so its footprint and rear position are wrong there. Facts resting on a footprint or a rear
# position lose confidence when such a vehicle turned within the fact's window. (Articulated modelling: Future work.)
TRAILER_TURN_DEG = 15.0  # heading change within a fact's window that counts as turning
TRAILER_TURN_FACTOR = 0.6  # assumption: a large, unmodelled error source, not a disqualifying one
FOOTPRINT_FACTS = {"left_of_center", "impact", "following_time_gap", "could_avoid", "lane_change"}


def _turned_in(tr: "Tracks", actor: Actor, t0: float, t1: float) -> float:
    """Heading change (deg, max - min) over the actor's usable samples within [t0, t1]."""
    t, h = tr.get(actor, "t"), np.unwrap(tr.get(actor, "heading"))
    m = (t >= t0 - 1e-9) & (t <= t1 + 1e-9) & tr.usable(actor)
    return float(np.degrees(h[m].max() - h[m].min())) if m.sum() >= 2 else 0.0


def _articulated_turns(tr: "Tracks", t0: float, t1: float) -> list[tuple[Actor, float]]:
    return [
        (a, d)
        for a in ("A", "B")
        if vehicles.get(tr.v[a].get("type")).articulated and (d := _turned_in(tr, a, t0, t1)) > TRAILER_TURN_DEG
    ]


def trailer_turn_penalty(facts: list[Fact], tr: "Tracks") -> list[Fact]:
    out = []
    for f in facts:
        win = f.evidence.get("window_s") if isinstance(f.evidence, dict) else None
        turns = _articulated_turns(tr, float(win[0]), float(win[1])) if f.type in FOOTPRINT_FACTS and win else []
        if not turns:
            out.append(f)
            continue
        who = ", ".join(f"{a} ({d:.0f} deg)" for a, d in turns)
        note = (
            f" Semi with trailer turning in this window: {who}. It is modelled as one rectangle, but the trailer "
            f"swings and doesn't follow the tractor's path, so its footprint and rear position are uncertain here "
            f"(confidence x{TRAILER_TURN_FACTOR})."
        )
        out.append(
            f.model_copy(
                update={
                    "confidence": round(f.confidence * TRAILER_TURN_FACTOR, 3),
                    "evidence": {
                        **f.evidence,
                        "method": str(f.evidence.get("method", "")) + note,
                        "articulated_turn": {a: round(d, 1) for a, d in turns},
                    },
                }
            )
        )
    return out


def articulated_warning(scene: dict, facts: list[Fact]) -> str | None:
    """The report's warning when a semi with trailer turned before the impact (None otherwise)."""
    tr = Tracks(scene)
    turns = _articulated_turns(tr, max(0.0, tr.t_imp - 3.0), tr.t_imp)
    if not turns:
        return None
    who = ", ".join(f"{a} turned {d:.0f} deg" for a, d in turns)
    hit = sorted({f.id for f in facts if isinstance(f.evidence, dict) and f.evidence.get("articulated_turn")})
    return (
        f"Semi with trailer: {who} in the 3 s before the impact. It is modelled as one rectangle (tractor + trailer); "
        f"in a turn the trailer doesn't follow the tractor's path, so its footprint and rear position are uncertain. "
        + (f"Facts using them have lower confidence: {', '.join(hit)}." if hit else "No fact used them.")
    )


OVERLAY_SPEED_CONFIDENCE = 0.9  # the dashcam's own GPS speed, read by OCR: GPS lags ~0.5-1 s and updates at ~1 Hz


def extract(
    scene: dict, meta: CaseMeta, report: dict, light_frames: Sequence[str] | None = None, overlay: dict | None = None
) -> list[Fact]:
    """Facts with margins from the error model matching the case's calibration source (report's calibration_source;
    cases from before it existed use the realistic model)."""
    with em.use(report.get("calibration_source")):
        return _extract(scene, meta, report, light_frames, overlay)


def _extract(
    scene: dict, meta: CaseMeta, report: dict, light_frames: Sequence[str] | None = None, overlay: dict | None = None
) -> list[Fact]:
    tr = Tracks(scene)
    nid = _Ids()
    facts: list[Fact] = []
    base = float(report.get("confidence", 0.8))
    t_imp = tr.t_imp
    off = float(scene["road"].get("stop_line_offset_m", 7.5))
    template = scene["road"]["template"]
    other: dict[Actor, Actor] = {"A": "B", "B": "A"}

    # --- speed vs the posted limit (mean over the 2 s before impact, excluding the last 0.3 s). The limit is the
    # user's; failing that, a posted-limit display burned into the video. A's speed is the dashcam's own speed
    # overlay when the clip has one (the reconstruction's value is kept alongside for comparison).
    from . import overlay as ovl

    limit = meta.posted_limit_mph or (overlay or {}).get("limit_mph")
    limit_src = "entered by the user" if meta.posted_limit_mph else "read from the dashcam overlay (OCR)"
    if limit:
        for actor in ("A", "B"):
            t0, t1, rec_mph = pre_impact_speed_mph(tr, actor)
            ocr = ovl.speed_at(overlay, t0, t1) if actor == "A" else []
            if len(ocr) >= 2:
                mph, conf = float(np.mean(ocr)), OVERLAY_SPEED_CONFIDENCE
                method = f"dashcam's burned-in speed overlay (OCR, {len(ocr)} readings), 2 s before impact"
            elif rec_mph is not None:
                mph, conf, method = (
                    rec_mph,
                    track_confidence(tr, actor, t0, t1, base),
                    "smoothed track speed, 2 s before impact",
                )
            else:
                continue
            value = {
                "speed_mph": round(mph, 1),
                "limit_mph": float(limit),
                "over_mph": round(mph - float(limit), 1),
                "limit_source": limit_src,
            }
            if len(ocr) >= 2 and rec_mph is not None:
                value["reconstructed_mph"] = round(rec_mph, 1)
            if len(ocr) < 2:  # a reconstructed speed: its measured error (the overlay's own GPS error isn't modelled)
                value["over_mph_sigma"] = round(_speed_sigma(actor, mph / MPH) * MPH, 2)
            facts.append(
                Fact(
                    id=nid(),
                    actor=actor,
                    type="speed_over_limit",
                    t=round(t0, 2),
                    value=value,
                    confidence=conf,
                    evidence={**tr.span(t0, t1), "method": method},
                )
            )

    # --- left of the centre line (Tex. Transp. Code § 545.051; text in crashlens/fault/statutes/tx_transp_545.md)
    centre = scene["road"].get("centre_line_x")
    if centre is not None:
        facts += left_of_center_facts(scene, tr, nid, float(centre), base)

    # --- light state as each vehicle crossed its stop line
    sig_by_actor = {s["faces"]: s for s in scene.get("signals", [])}
    inferred = set(report.get("signals_inferred", []))
    if template == "intersection_signal_4way":
        for actor in ("A", "B"):
            sig = sig_by_actor.get(actor)
            if not sig:
                continue
            t_cross = stop_line_crossing(tr, actor, off)
            t_eval = t_cross if t_cross is not None else max(0.0, t_imp - 0.5)
            state, gap_s = state_near(sig["states"], t_eval)
            if state == "unknown":
                continue
            seen = sig["id"] not in inferred
            if seen and light_frames:
                lo, hi = int(max(0, t_eval - 0.3) * 10), int((t_eval + 0.3) * 10) + 1
                win = [s for s in light_frames[lo:hi] if s != "unknown"]
                agree = sum(1 for s in win if s == state) / len(win) if win else 0.5
                conf = 0.55 + 0.4 * agree
            else:
                conf = 0.55  # inferred from the other approach's phase, not seen directly
            if gap_s > 0:
                conf *= 0.85  # the light was read up to 2 s away from the crossing, not at it
            facts.append(
                Fact(
                    id=nid(),
                    actor=actor,
                    type="signal_state_at_entry",
                    t=round(t_eval, 2),
                    value={"signal_state": state, "crossed_stop_line": t_cross is not None},
                    confidence=round(min(conf, base + 0.05), 2),
                    evidence={
                        **tr.span(t_eval - 0.3, t_eval + 0.3),
                        "method": "traffic light colour (HSV) at stop-line crossing"
                        if seen
                        else f"inferred from {other[actor]}'s light: same phase on the same axis, opposite across",
                        **({} if seen else {"inferred": True}),  # never firm on its own (fault/engine.py)
                    },
                )
            )

    # --- stop sign compliance
    if template == "intersection_stop_4way":
        for actor in ("A", "B"):
            t_cross = stop_line_crossing(tr, actor, off)
            if t_cross is None:
                continue
            t, sp = tr.get(actor, "t"), tr.get(actor, "speed")
            m = (t >= t_cross - 3.0) & (t <= t_cross)
            slow = sp[m] < 0.5
            run, best = 0, 0
            for s in slow:
                run = run + 1 if s else 0
                best = max(best, run)
            stopped = best / scene["fps"] >= 0.5
            hold = max(1, int(round(0.5 * scene["fps"])))
            sm = sp[m]
            stop_speed = (
                float(min(sm[i : i + hold].max() for i in range(len(sm) - hold + 1))) if len(sm) >= hold else None
            )  # the lowest speed held for 0.5 s: "stopped" is this under 0.5 m/s
            facts.append(
                Fact(
                    id=nid(),
                    actor=actor,
                    type="stopped_at_stop_sign",
                    t=round(t_cross, 2),
                    value={
                        "stopped": stopped,
                        "min_speed_mph": round(float(sp[m].min()) * MPH if m.any() else 0.0, 1),
                        **(
                            {
                                "stop_speed_ms": round(stop_speed, 2),
                                "stop_speed_ms_sigma": round(_speed_sigma(actor, stop_speed), 2),
                            }
                            if stop_speed is not None
                            else {}
                        ),
                    },
                    confidence=track_confidence(tr, actor, t_cross - 3.0, t_cross, base),
                    evidence={
                        **tr.span(t_cross - 3.0, t_cross),
                        "method": "speed under 0.5 m/s for 0.5 s before the line",
                    },
                )
            )

    # --- left turn + time-to-collision of the oncoming vehicle when the turn began
    lane_w = float(scene["road"]["lane_width_m"])
    for actor in ("A", "B"):
        turn = left_turn(tr, actor, other[actor], lane_w) if template.startswith("intersection") else None
        if turn is not None:
            total, t_turn = turn
            facts.append(
                Fact(
                    id=nid(),
                    actor=actor,
                    type="turning_left",
                    t=round(t_turn, 2),
                    value={"heading_change_deg": round(total, 1)},
                    confidence=track_confidence(tr, actor, t_turn, t_imp, base),
                    evidence={
                        **tr.span(t_turn, t_imp),
                        "method": "turned left across the oncoming lane before impact (heading change and leftward "
                        "drift)",
                    },
                )
            )
            o = other[actor]
            # distance from the other vehicle's front to the impact point along its path, over its speed
            ox, oy, oh, ov = (tr.at(o, k2, t_turn) for k2 in ("x", "y", "heading", "speed"))
            ix, iy = scene["impact"]["pos"]
            nose = (ox + math.cos(oh) * tr.v[o]["size"][0] / 2, oy + math.sin(oh) * tr.v[o]["size"][0] / 2)
            dist = max(0.0, (ix - nose[0]) * math.cos(oh) + (iy - nose[1]) * math.sin(oh))
            if ov > 0.5:
                ttc = dist / ov
                facts.append(
                    Fact(
                        id=nid(),
                        actor=actor,
                        type="oncoming_ttc_s",
                        t=round(t_turn, 2),
                        value={
                            "ttc_s": round(ttc, 2),
                            "ttc_s_sigma": round(
                                ttc * math.sqrt(2) * em.MODEL["ego_speed_rel_sd"]  # the camera car: scale cancels
                                if o == "A"
                                else math.hypot(
                                    _dist_sigma(tr, o, t_turn, dist) / ov, dist * _speed_sigma(o, ov) / ov**2
                                ),
                                2,
                            ),
                            "other": o,
                            "distance_m": round(dist, 1),
                        },
                        confidence=round(
                            min(
                                track_confidence(tr, o, t_turn, t_imp, base),
                                track_confidence(tr, actor, t_turn, t_imp, base),
                            ),
                            2,
                        ),
                        evidence={
                            **tr.span(t_turn - 0.2, t_turn + 0.2),
                            "method": "other vehicle's distance to the conflict point / its speed",
                        },
                    )
                )

    # --- rear-end setup: following gap 3 s before impact
    ha, hb = tr.get("A", "heading"), tr.get("B", "heading")
    # Judge the configuration before the crash: at and after impact the cars move together.
    kp = int(np.argmin(np.abs(tr.t - max(0.0, t_imp - 1.0))))
    same_dir = abs((hb[kp] - ha[kp] + math.pi) % (2 * math.pi) - math.pi) < math.radians(20)
    impact_actor: Actor = "A"
    follower_certain = False
    if same_dir:
        ax_, ay_ = tr.get("A", "x")[kp], tr.get("A", "y")[kp]
        bx_, by_ = tr.get("B", "x")[kp], tr.get("B", "y")[kp]
        d_ahead = (bx_ - ax_) * math.cos(ha[kp]) + (by_ - ay_) * math.sin(ha[kp])
        d_side = -(bx_ - ax_) * math.sin(ha[kp]) + (by_ - ay_) * math.cos(ha[kp])
        # A is the camera car and the camera faces forward: a B measured (seen) at kp has positive depth, so it is
        # ahead and A follows. No calibration error can flip that. The order is ambiguous only when B is beside A:
        # not clear of A along the road (centre distance under the two half-lengths) or more than half a lane to the
        # side. B not seen at kp (e.g. behind A): the order isn't observed and no one is charged as the follower.
        seen_b = bool(tr.usable("B")[kp])
        half_lengths = (tr.v["A"]["size"][0] + tr.v["B"]["size"][0]) / 2
        beside = d_ahead <= half_lengths or abs(d_side) > float(scene["road"]["lane_width_m"]) / 2
        ahead_b = True if seen_b else d_ahead > 0
        follower_certain = bool(seen_b and tr.usable("A")[kp] and not beside)
        follower: Actor = "A" if ahead_b else "B"
        lead = other[follower]
        impact_actor = follower  # rules read the impact type off the driver they charge
        tg = max(0.0, t_imp - 3.0)
        fx, fy, fh, fv = (tr.at(follower, k2, tg) for k2 in ("x", "y", "heading", "speed"))
        lx, ly = tr.at(lead, "x", tg), tr.at(lead, "y", tg)
        gap = (
            (lx - fx) * math.cos(fh)
            + (ly - fy) * math.sin(fh)
            - (tr.v[follower]["size"][0] + tr.v[lead]["size"][0]) / 2
        )
        # Following applies only with both cars confidently in the same lane: their across-road offset (in the
        # follower's frame) is under half a lane by 2 sigma of the measured across-road error, on measured samples.
        kg = int(np.argmin(np.abs(tr.t - tg)))
        lat_off = -(lx - fx) * math.sin(fh) + (ly - fy) * math.cos(fh)
        lw_g = float(scene["road"]["lane_width_m"])
        # From the paint where both have a lane position: both inside the same lane by 2 sigma of the measured
        # lane-relative error (AV2); else from world coordinates.
        lf, ll = lane_of(tr, follower)[kg], lane_of(tr, lead)[kg]
        lsig = em.lane_sigma(max(5.0, _range(tr, "B", tg)))
        if lsig is not None and np.isfinite(lf) and np.isfinite(ll):
            i_lane, m = math.floor(lf), 2 * lsig
            same_lane = i_lane + m < ll < i_lane + 1 - m and i_lane + m < lf < i_lane + 1 - m
            same_basis = "lane paint"
        else:
            same_lane = (
                bool(tr.usable(follower)[kg] and tr.usable(lead)[kg])
                and abs(lat_off) + 2 * em.lat_sigma(_range(tr, "B", tg)) < lw_g / 2
            )
            same_basis = "world coordinates (no lane paint)"
        if fv > 1.0 and same_lane:
            facts.append(
                Fact(
                    id=nid(),
                    actor=follower,
                    type="following_time_gap",
                    t=round(tg, 2),
                    value={
                        "gap_s": round(max(0.0, gap) / fv, 2),
                        "gap_s_sigma": round(
                            math.hypot(
                                em.along_sigma(_range(tr, "B", tg)) / fv,
                                max(0.0, gap) * _speed_sigma(follower, fv) / fv**2,
                            ),
                            2,
                        ),
                        "gap_m": round(max(0.0, gap), 1),
                        "same_lane_basis": same_basis,
                    },
                    confidence=round(
                        min(
                            track_confidence(tr, follower, tg, t_imp, base), track_confidence(tr, lead, tg, t_imp, base)
                        ),
                        2,
                    ),
                    evidence={
                        **tr.span(tg - 0.2, tg + 0.2),
                        "method": "bumper-to-bumper gap / follower speed, 3 s before impact",
                    },
                )
            )

    # --- braking onset: first deceleration over 3 m/s^2 in the 4 s before impact that is sustained for 0.3 s,
    # sheds at least 2.5 m/s within a second, and happens while the vehicle is actually observed
    for actor in ("A", "B"):
        t, sp, sg = tr.get(actor, "t"), tr.get(actor, "speed"), tr.get(actor, "sigma")
        acc = np.gradient(sp, t)
        hold = max(1, int(round(0.3 * tr.fps)))
        # The smoother needs time to settle after a vehicle is first seen clearly; a "deceleration" right at the
        # start of the observed span is that settling, not braking.
        seen = np.where(sg < OBSERVED_SIGMA)[0]
        settled = float(t[seen[0]]) + 0.4 if seen.size else float("inf")
        win = np.where((t >= max(t_imp - 4.0, settled)) & (t <= t_imp - 0.1))[0]
        onset = None
        for i in win:
            j = min(len(t) - 1, i + hold)
            k1 = min(len(t) - 1, i + int(tr.fps))
            if (
                sg[i] < OBSERVED_SIGMA
                and np.all(acc[i : j + 1] < -BRAKE_DECEL)
                and sp[i] - sp[k1] >= 2.5
                and t[k1] <= t_imp + 0.05
            ):
                onset = float(t[i])
                break
        if onset is not None:
            facts.append(
                Fact(
                    id=nid(),
                    actor=actor,
                    type="braking_onset",
                    t=round(onset, 2),
                    value={
                        "t_before_impact_s": round(t_imp - onset, 2),
                        "speed_mph": round(tr.at(actor, "speed", onset) * MPH, 1),
                    },
                    confidence=track_confidence(tr, actor, onset, t_imp, base * 0.9),
                    evidence={**tr.span(onset - 0.2, onset + 0.3), "method": "deceleration above 3 m/s² (≈0.3 g)"},
                )
            )

    # --- lane change in the 3 s before impact, alongside the other car. From the lane paint where it is visible
    # (lanes crossed, free of the calibration's scale error) with a consistent heading change; else from world
    # coordinates (with the calibration bias's drift with range in the sigma) at lower confidence.
    lw = float(scene["road"]["lane_width_m"])
    for actor in ("A", "B"):
        t, x, y, h = tr.get(actor, "t"), tr.get(actor, "x"), tr.get(actor, "y"), tr.get(actor, "heading")
        win = (t >= t_imp - 3.0) & (t <= t_imp)
        if not win.any() or not same_dir:
            continue
        o = other[actor]
        tw, hw = t[win], np.unwrap(h[win]) - float(h[win][0])
        r_mid = max(5.0, _range(tr, actor, t_imp - 1.5))
        lv = lane_of(tr, actor)[win]
        lsig = em.lane_sigma(r_mid)
        t_lc = None
        if lsig is not None and np.isfinite(lv).mean() >= LANE_MIN_COVER:
            s0 = _nanmed(lv[tw <= tw[0] + 0.6])
            s1 = _nanmed(lv[(tw >= t_imp - 0.8) & (tw <= t_imp - 0.1)])
            if s0 is not None and s1 is not None:
                m = 2 * lsig
                crossed = [
                    line
                    for line in range(math.ceil(min(s0, s1)), math.floor(max(s0, s1)) + 1)
                    if (s0 - line) * (s1 - line) < 0 and min(abs(s0 - line), abs(s1 - line)) > m
                ]
                # heading: a real lane change turns toward the line (right = clockwise); a drift that only follows
                # the range (calibration bias) doesn't. Threshold: 2 sigma of heading from the across-road error.
                v_mean = max(1.0, float(np.mean(tr.get(actor, "speed")[win])))
                sig_h = math.atan2(_lat_change_sigma(tr, actor, t_imp - 1.5, 1.0), v_mean * 1.0)
                right = s1 > s0
                turned = (float(hw.min()) < -2 * sig_h) if right else (float(hw.max()) > 2 * sig_h)
                if crossed and turned:
                    line = crossed[0]
                    side = np.sign(lv - line) == np.sign(s1 - line)
                    t_lc = float(tw[int(np.argmax(side & np.isfinite(lv)))])
                    basis, move, move_sig, unit = "lane paint", s1 - s0, lsig, "lanes"
                    direction, factor = ("right" if right else "left"), 1.0
        else:
            h0 = float(h[win][0])
            lat = -(x[win] - x[win][0]) * math.sin(h0) + (y[win] - y[win][0]) * math.cos(h0)
            r0, r1 = _range(tr, actor, float(tw[0])), _range(tr, actor, float(tw[-1]))
            sig_lc = math.hypot(
                _lat_change_sigma(tr, actor, t_imp, 3.0), em.lat_bias_drift_sigma(r0, r1) if actor != "A" else 0.0
            )
            if abs(float(lat[-1])) - 2 * sig_lc > 0.6 * lw:  # more than 60 % of a lane, by 2 sigma
                t_lc = float(tw[int(np.argmax(np.abs(lat) > 0.5 * lw))])
                basis, move, move_sig, unit = "world coordinates (no lane paint)", float(lat[-1]), sig_lc, "m"
                direction, factor = ("left" if lat[-1] > 0 else "right"), WORLD_LANE_FACTOR
        if t_lc is None:
            continue
        px, py, ph, pv = (tr.at(o, k2, t_lc) for k2 in ("x", "y", "heading", "speed"))
        mx, my = tr.at(actor, "x", t_lc), tr.at(actor, "y", t_lc)
        gap = (
            abs((mx - px) * math.cos(ph) + (my - py) * math.sin(ph)) - (tr.v[o]["size"][0] + tr.v[actor]["size"][0]) / 2
        )
        if pv <= 1.0:
            continue
        causal = lane_entry_margin(tr, scene, meta, actor, o, follower)
        facts.append(
            Fact(
                id=nid(),
                actor=actor,
                type="lane_change",
                t=round(t_lc, 2),
                value={
                    "gap_s": round(max(0.0, gap) / pv, 2),
                    "gap_s_sigma": round(
                        math.hypot(
                            em.along_sigma(_range(tr, "B", t_lc)) / pv, max(0.0, gap) * _speed_sigma(o, pv) / pv**2
                        ),
                        2,
                    ),
                    "lateral_move": round(move, 2),
                    "lateral_move_sigma": round(move_sig, 3),
                    "lateral_move_unit": unit,
                    "direction": direction,
                    "basis": basis,
                    **causal,
                },
                confidence=round(track_confidence(tr, actor, t_lc - 1, t_imp, base * 0.9) * factor, 3),
                evidence={
                    **tr.span(t_lc - 0.5, t_imp),
                    "method": (
                        "crossed a lane line by 2 sigma (lane paint) with a heading change toward it"
                        if basis == "lane paint"
                        else "lateral move > 60% of a lane by 2 sigma in world coordinates (no lane paint: lower "
                        "confidence)"
                    )
                    + "; gap to the car in the target lane",
                },
            )
        )

    # --- could each driver have stopped in time once the hazard appeared?
    def hazard_time(driver: Actor) -> float | None:
        o = other[driver]
        f = {x.type: x for x in facts if x.actor == o}
        if "turning_left" in f:
            return f["turning_left"].t
        if "braking_onset" in f and same_dir:
            return f["braking_onset"].t
        t_cross = stop_line_crossing(tr, o, off)
        if t_cross is not None:
            return t_cross
        return max(0.0, t_imp - 2.5)

    for driver in ("A", "B"):
        th = hazard_time(driver)
        if th is None or th >= t_imp:
            continue
        v = tr.at(driver, "speed", th)
        if v < 1.0:
            continue
        vt = vehicles.get(tr.v[driver].get("type"))
        g_lo, g_hi, g_typ = vt.brake_decel_g
        d_stop = stop_distance(v, meta.surface, g_typ)
        d_short, d_long = stop_distance(v, meta.surface, g_hi), stop_distance(v, meta.surface, g_lo)
        ix, iy = scene["impact"]["pos"]
        dx, dy, dh = tr.at(driver, "x", th), tr.at(driver, "y", th), tr.at(driver, "heading", th)
        nose = (dx + math.cos(dh) * tr.v[driver]["size"][0] / 2, dy + math.sin(dh) * tr.v[driver]["size"][0] / 2)
        gap_m = max(0.0, math.hypot(ix - nose[0], iy - nose[1]))
        a_eff = min(g_typ, MU.get(meta.surface or "dry", 0.7)) * G
        sig_stop = (T_REACT + v / a_eff) * _speed_sigma(driver, v)  # d(stop distance)/dv x speed error
        sig_margin = math.hypot(_dist_sigma(tr, driver, th, gap_m), sig_stop)
        facts.append(
            Fact(
                id=nid(),
                actor=driver,
                type="could_avoid",
                t=round(th, 2),
                value={
                    "could_avoid": d_stop < gap_m,
                    "margin_m": round(gap_m - d_stop, 1),
                    "margin_m_sigma": round(sig_margin, 2),
                    "stop_distance_m": round(d_stop, 1),
                    "gap_m": round(gap_m, 1),
                    "speed_mph": round(v * MPH, 1),
                    "stop_distance_range_m": [round(d_short, 1), round(d_long, 1)],
                    "brake_decel_g": [g_lo, g_hi, g_typ],
                    "vehicle_type": vt.id,
                    "within_braking_uncertainty": d_short < gap_m < d_long,
                },
                confidence=round(
                    track_confidence(tr, driver, th, t_imp, base)
                    * 0.85
                    * (BRAKE_RANGE_FACTOR if d_short < gap_m < d_long else 1.0),
                    2,
                ),
                evidence={
                    **tr.span(th - 0.2, th + 0.2),
                    "method": (
                        f"d = v·{T_REACT:.1f} s + v²/(2·a·g), a = {g_typ:.2f} g for a {vt.label.lower()} "
                        f"(range {g_lo:.2f}-{g_hi:.2f} g), capped by the road's friction "
                        f"{MU.get(meta.surface or 'dry', 0.7)}; vs distance to the impact point"
                        + (
                            ". The answer changes within the vehicle's braking range: lower confidence"
                            if d_short < gap_m < d_long
                            else ""
                        )
                    ),
                },
            )
        )

    # --- the impact itself
    imp = scene["impact"]
    facts.append(
        Fact(
            id=nid(),
            actor=impact_actor,
            type="impact",
            t=round(t_imp, 2),
            value={
                "impact_type": imp["type"],
                "contact": imp["contact"],
                "closing_speed_ms": imp["closing_speed"],
                **({"follower_certain": follower_certain} if same_dir else {}),
            },
            confidence=round(min(0.95, base + 0.05), 2),
            evidence={**tr.span(t_imp - 0.2, t_imp + 0.2), "method": "first overlap of the two footprints"},
        )
    )
    return only_measured(trailer_turn_penalty(facts, tr), tr)
