"""Ground-truth crash scenarios for rendering synthetic dashcam clips in Blender.

Each scenario is exact kinematics in scene coordinates (x east, y north, metres; heading = atan2(vy, vx)),
sampled at 30 Hz, with the impact time solved from oriented-rectangle contact (shapely). The output is a
`truth.json` (Scene schema + a `meta` block) that `blender/render_dashcam.py` animates and films from a
camera mounted in vehicle A. The same file is the reference the reconstruction is scored against.

Run:  backend/.venv/bin/python backend/scripts/scenarios.py [out_dir]   (default: samples/)
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from shapely.affinity import rotate, translate
from shapely.geometry import box

FPS = 30
LANE_W = 3.66
SIZES = {"car": (4.5, 1.8), "suv": (4.8, 1.9), "pickup": (5.8, 2.0)}
ROOT = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------ paths
@dataclass
class Path2:
    """Polyline of straight and circular-arc segments, evaluated by arc length."""

    x: float
    y: float
    heading: float
    segs: list[tuple[float, float]] = field(default_factory=list)  # (length, curvature)

    def line(self, length: float) -> "Path2":
        self.segs.append((length, 0.0))
        return self

    def arc(self, radius: float, angle_deg: float) -> "Path2":
        """Positive angle turns left (counter-clockwise)."""
        a = math.radians(angle_deg)
        self.segs.append((radius * abs(a), math.copysign(1 / radius, a)))
        return self

    def at(self, s: float) -> tuple[float, float, float]:
        x, y, h = self.x, self.y, self.heading
        if s < 0:  # extend backwards along the initial heading
            return x + s * math.cos(h), y + s * math.sin(h), h
        for length, k in self.segs:
            d = min(s, length)
            if k == 0:
                x, y = x + d * math.cos(h), y + d * math.sin(h)
            else:
                r = 1 / k
                nh = h + d * k
                x, y = x + r * (math.sin(nh) - math.sin(h)), y - r * (math.cos(nh) - math.cos(h))
                h = nh
            s -= d
            if s <= 0:
                return x, y, h
        return x + s * math.cos(h), y + s * math.sin(h), h  # past the end: keep going straight


# ------------------------------------------------------------------ actors
@dataclass
class Actor:
    id: str
    type: str
    color: str
    path: Path2
    speed: Callable[[float], float]  # m/s as a function of time (pre-impact)
    s0: float = 0.0  # arc length at t = 0

    @property
    def size(self) -> tuple[float, float]:
        return SIZES[self.type]


def integrate(actor: Actor, times: list[float]) -> list[float]:
    """Arc length at each time (trapezoid on the speed profile, sub-stepped)."""
    out, s, prev = [], actor.s0, times[0]
    for t in times:
        n = 8
        for k in range(n):
            a = prev + (t - prev) * k / n
            b = prev + (t - prev) * (k + 1) / n
            s += 0.5 * (actor.speed(a) + actor.speed(b)) * (b - a)
        out.append(s)
        prev = t
    return out


def footprint(x: float, y: float, h: float, size: tuple[float, float]):
    length, width = size
    return translate(
        rotate(box(-length / 2, -width / 2, length / 2, width / 2), h, use_radians=True, origin=(0, 0)), x, y
    )


@dataclass
class Scenario:
    name: str
    title: str
    template: str
    location_type: str
    lanes_per_dir: int
    duration: float
    t_impact: float
    a: Actor
    b: Actor
    limit_mph: float
    signals: list[dict]
    impact_type: str
    contact: dict[str, str]
    expect: str  # who the law should charge, for the README / score sheet
    shift: str = "A"  # whose start solve_offset moves to make the contact happen at t_impact
    left_line: str = "unknown"  # what the left line of A's lane is (the user's answer at calibration)
    variant: str = "core"  # core | borderline (near a rule's threshold) | near-miss (no rule should fire wrongly)


def solve_offset(sc: Scenario) -> None:
    """Shift A's start (or B's, if sc.shift == "B") so the two footprints first touch exactly at t_impact."""
    if sc.shift == "B":
        sc.a, sc.b = sc.b, sc.a
        try:
            _solve_offset(sc)
        finally:
            sc.a, sc.b = sc.b, sc.a
    else:
        _solve_offset(sc)


def _solve_offset(sc: Scenario) -> None:
    dt = 1 / 120
    times = [i * dt for i in range(int(sc.duration / dt) + 1)]
    sb = integrate(sc.b, times)
    pb = [footprint(*sc.b.path.at(s), sc.b.size) for s in sb]

    def first_contact(s0: float) -> float | None:
        sc.a.s0 = s0
        for t, a_s, fb in zip(times, integrate(sc.a, times), pb):
            if footprint(*sc.a.path.at(a_s), sc.a.size).intersects(fb):
                return t
        return None

    # Contact time is not monotonic in the start offset (A can pass before B arrives), so guess from
    # where B is at t_impact, then scan coarse -> fine for the offset whose first contact is closest.
    k = round(sc.t_impact / dt)
    sc.a.s0 = 0.0
    a_s = integrate(sc.a, times)[k]
    bx, by, _ = sc.b.path.at(sb[k])
    ax, ay, ah = sc.a.path.at(a_s)
    guess = (bx - ax) * math.cos(ah) + (by - ay) * math.sin(ah)  # along A's heading, A's s at t=0 is 0

    def err(s0: float) -> float:
        t = first_contact(s0)
        return abs(t - sc.t_impact) if t is not None else 99.0

    best = guess
    for step, span in ((0.5, 20.0), (0.05, 0.6), (0.005, 0.06)):
        cands = [best + step * i for i in range(-round(span / step), round(span / step) + 1)]
        best = min(cands, key=err)
    sc.a.s0 = best
    got = first_contact(best)
    assert got is not None and abs(got - sc.t_impact) < 0.02, (sc.name, got)


def simulate(sc: Scenario) -> dict:
    solve_offset(sc)
    n = round(sc.duration * FPS)
    times = [i / FPS for i in range(n + 1)]
    k_imp = round(sc.t_impact * FPS)
    tracks: dict[str, list[dict]] = {}
    for actor in (sc.a, sc.b):
        tr = []
        for t, s in zip(times, integrate(actor, times)):
            x, y, h = actor.path.at(s)
            tr.append({"t": round(t, 4), "x": x, "y": y, "heading": h, "speed": actor.speed(t), "sigma": 0.0})
        tracks[actor.id] = tr

    # Post-impact: a crude momentum exchange so the clip looks like a crash, not a pass-through.
    pa, pb = tracks["A"][k_imp], tracks["B"][k_imp]
    ma, mb = sc.a.size[0] * sc.a.size[1], sc.b.size[0] * sc.b.size[1]
    vx = (ma * pa["speed"] * math.cos(pa["heading"]) + mb * pb["speed"] * math.cos(pb["heading"])) / (ma + mb)
    vy = (ma * pa["speed"] * math.sin(pa["heading"]) + mb * pb["speed"] * math.sin(pb["heading"])) / (ma + mb)
    closing = math.hypot(
        pa["speed"] * math.cos(pa["heading"]) - pb["speed"] * math.cos(pb["heading"]),
        pa["speed"] * math.sin(pa["heading"]) - pb["speed"] * math.sin(pb["heading"]),
    )
    nose = (pa["x"] + math.cos(pa["heading"]) * sc.a.size[0] / 2, pa["y"] + math.sin(pa["heading"]) * sc.a.size[0] / 2)
    v0 = math.hypot(vx, vy)
    ux, uy = (vx / v0, vy / v0) if v0 > 1e-6 else (0.0, 0.0)
    for aid, spin, decel in (("A", -0.2, 7.5), ("B", 0.8, 5.5)):
        x0, y0, h0 = tracks[aid][k_imp]["x"], tracks[aid][k_imp]["y"], tracks[aid][k_imp]["heading"]
        stop_t = v0 / decel
        for p in tracks[aid][k_imp + 1 :]:
            tt = min(p["t"] - sc.t_impact, stop_t)
            d = v0 * tt - 0.5 * decel * tt * tt
            p["x"], p["y"] = x0 + ux * d, y0 + uy * d
            p["heading"] = h0 + spin * (1 - math.exp(-2.5 * tt))
            p["speed"] = max(0.0, v0 - decel * tt)

    for tr in tracks.values():
        for p in tr:
            for key in ("x", "y", "heading", "speed"):
                p[key] = round(p[key], 4)

    return {
        "case_id": sc.name,
        "evidence_sha256": "0" * 64,  # placeholder: the rendered clip is hashed on upload
        "fps": FPS,
        "duration_s": sc.duration,
        "clip_offset_s": 0.0,
        "road": {
            "template": sc.template,
            "lanes_per_dir": sc.lanes_per_dir,
            "lane_width_m": LANE_W,
            "stop_line_offset_m": 7.5,
        },
        "signals": sc.signals,
        "vehicles": [
            {"id": act.id, "type": act.type, "size": list(act.size), "color": act.color, "track": tracks[act.id]}
            for act in (sc.a, sc.b)
        ],
        "impact": {
            "t": sc.t_impact,
            "pos": [round(nose[0], 3), round(nose[1], 3)],
            "type": sc.impact_type,
            "closing_speed": round(closing, 3),
            "contact": sc.contact,
        },
        "meta": {
            "title": sc.title,
            "location_type": sc.location_type,
            "posted_limit_mph": sc.limit_mph,
            "expect": sc.expect,
            "left_line": sc.left_line,
            "variant": sc.variant,
        },
    }


# ------------------------------------------------------------------ the scenarios
def _const(v: float) -> Callable[[float], float]:
    return lambda t: v


def _ramp(t0: float, t1: float, v0: float, v1: float) -> Callable[[float], float]:
    def f(t: float) -> float:
        if t <= t0:
            return v0
        if t >= t1:
            return v1
        return v0 + (v1 - v0) * (t - t0) / (t1 - t0)

    return f


def left_turn() -> Scenario:
    # A northbound at 40 mph; B southbound slows and turns left (east) across A's path. Both on green.
    a = Actor("A", "car", "#3b82f6", Path2(LANE_W / 2, 0.0, math.pi / 2).line(400), _const(17.9))
    r = 7.5
    y_turn = r - LANE_W / 2  # arc ends in the eastbound lane (y = -LANE_W/2)
    b_path = Path2(-LANE_W / 2, 45.0, -math.pi / 2).line(45.0 - y_turn).arc(r, 90).line(80)
    b = Actor("B", "pickup", "#b91c1c", b_path, _ramp(2.0, 4.2, 11.0, 6.0))
    green = [{"t": 0.0, "s": "green"}]
    return Scenario(
        "left-turn",
        "Left turn across oncoming traffic, both on green",
        "intersection_signal_4way",
        "intersection_signal",
        1,
        8.0,
        5.0,
        a,
        b,
        35,
        [
            {"id": "SA", "pos": [LANE_W + 1.2, 12.0], "faces": "A", "states": green},
            {"id": "SB", "pos": [-LANE_W - 1.2, -12.0], "faces": "B", "states": green},
        ],
        "angle",
        {"A": "front", "B": "right_side"},
        "B (failed to yield turning left, § 545.152)",
    )


def red_light() -> Scenario:
    # A northbound on green at 35 mph; B eastbound runs its red at 38 mph and is hit on its left side.
    a = Actor("A", "car", "#3b82f6", Path2(LANE_W / 2, 0.0, math.pi / 2).line(400), _const(15.6))
    b = Actor("B", "suv", "#e5e7eb", Path2(-83.0, -LANE_W / 2, 0.0).line(400), _const(17.0))
    return Scenario(
        "red-light",
        "Cross traffic runs a red light",
        "intersection_signal_4way",
        "intersection_signal",
        1,
        8.0,
        5.0,
        a,
        b,
        35,
        [
            {"id": "SA", "pos": [LANE_W + 1.2, 12.0], "faces": "A", "states": [{"t": 0.0, "s": "green"}]},
            {"id": "SB", "pos": [12.0, -LANE_W - 1.2], "faces": "B", "states": [{"t": 0.0, "s": "red"}]},
        ],
        "angle",
        {"A": "front", "B": "left_side"},
        "B (ran a red light, § 544.007)",
    )


def rear_end() -> Scenario:
    # A follows B at 45 mph about 0.9 s back; B brakes hard; A reacts late and rear-ends B.
    lane = LANE_W / 2 + LANE_W  # inner of two northbound lanes
    a = Actor("A", "car", "#3b82f6", Path2(lane, 0.0, math.pi / 2).line(500), _ramp(3.6, 5.6, 20.0, 9.0))
    b = Actor("B", "suv", "#334155", Path2(lane, 60.0, math.pi / 2).line(500), _ramp(2.6, 4.4, 20.0, 3.0))
    return Scenario(
        "rear-end",
        "Following too closely on a multi-lane road",
        "straight_multilane",
        "multilane_road",
        2,
        8.0,
        5.0,
        a,
        b,
        45,
        [],
        "rear_end",
        {"A": "front", "B": "rear"},
        "A (followed too closely, § 545.062)",
    )


# ------------------------------------------------------------------ the expanded set (fault layer under noise)
def scurve(p: Path2, shift: float, length: float) -> Path2:
    """A lane-change-like S-curve: `shift` metres to the left (negative: right) over `length` metres of road."""
    th = 2 * math.atan(abs(shift) / length)
    r = (length / 2) / math.sin(th)
    d = math.degrees(th) * (1 if shift > 0 else -1)
    return p.arc(r, d).arc(r, -d)


def _piece(*knots: tuple[float, float]) -> Callable[[float], float]:
    """Speed (m/s) piecewise-linear through (t, v) knots, held flat outside them."""

    def f(t: float) -> float:
        if t <= knots[0][0]:
            return knots[0][1]
        for (t0, v0), (t1, v1) in zip(knots, knots[1:]):
            if t <= t1:
                return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
        return knots[-1][1]

    return f


GREEN = [{"t": 0.0, "s": "green"}]
RED = [{"t": 0.0, "s": "red"}]


def _turn_signals(sa: list, sb: list) -> list[dict]:  # B southbound (left-turn layout)
    return [{"id": "SA", "pos": [LANE_W + 1.2, 12.0], "faces": "A", "states": sa},
            {"id": "SB", "pos": [-LANE_W - 1.2, -12.0], "faces": "B", "states": sb}]  # fmt: skip


def _cross_signals(sa: list, sb: list) -> list[dict]:  # B eastbound (red-light layout)
    return [{"id": "SA", "pos": [LANE_W + 1.2, 12.0], "faces": "A", "states": sa},
            {"id": "SB", "pos": [12.0, -LANE_W - 1.2], "faces": "B", "states": sb}]  # fmt: skip


def left_turn_by_camera_car() -> Scenario:
    # The camera car A turns left across oncoming B (southbound at 35 mph): A failed to yield.
    r = 9.0
    a_path = Path2(LANE_W / 2, -45.0, math.pi / 2).line(45.0 + LANE_W / 2 - r).arc(r, 90).line(80)
    a = Actor("A", "car", "#3b82f6", a_path, _piece((0.0, 13.0), (2.5, 8.0)))
    b = Actor("B", "suv", "#e5e7eb", Path2(-LANE_W / 2, 90.0, -math.pi / 2).line(400), _const(15.6))
    return Scenario("left-turn-camera-car", "The camera car turns left across oncoming traffic",
                    "intersection_signal_4way", "intersection_signal", 1, 8.0, 5.0, a, b, 35,
                    _turn_signals(GREEN, GREEN), "angle", {"A": "right_side", "B": "front"},
                    "A (failed to yield turning left, § 545.152)", shift="B")  # fmt: skip


def left_turn_late() -> Scenario:
    # Borderline: B turns left slowly in front of a farther-away A (larger time-to-collision at the turn).
    sc = left_turn()
    sc.b.speed = _ramp(2.0, 4.6, 11.0, 4.0)
    sc.name, sc.title, sc.t_impact, sc.duration = "left-turn-late", "Left turn, oncoming car farther away", 5.8, 8.5
    sc.variant = "borderline"
    return sc


def turn_barely_crosses() -> Scenario:
    # Borderline: B's left turn is cut short by the impact just after its front crosses the centre line.
    a = Actor("A", "car", "#3b82f6", Path2(LANE_W / 2, 0.0, math.pi / 2).line(400), _const(15.6))
    r = 12.0
    b_path = Path2(-LANE_W / 2, 45.0, -math.pi / 2).line(45.0 - (r - LANE_W / 2)).arc(r, 90).line(80)
    b = Actor("B", "pickup", "#b91c1c", b_path, _ramp(2.0, 3.4, 11.0, 8.0))
    return Scenario("turn-barely-crosses", "Left turn that barely crosses the centre line before the impact",
                    "intersection_signal_4way", "intersection_signal", 1, 7.0, 4.1, a, b, 35,
                    _turn_signals(GREEN, GREEN), "angle", {"A": "front", "B": "front"},
                    "B (failed to yield turning left, § 545.152)", variant="borderline")  # fmt: skip


def red_light_by_camera_car() -> Scenario:
    # The camera car A runs its red; B crosses on green and A hits B's left side.
    sc = red_light()
    sc.name, sc.title = "red-light-camera-car", "The camera car runs a red light"
    sc.signals = _cross_signals(RED, GREEN)
    sc.expect = "A (ran a red light, § 544.007)"
    return sc


def red_light_speeding() -> Scenario:
    # B runs a red light; A (on green) is doing 50 in a 35: B is at fault, A's speed is a secondary finding.
    sc = red_light()
    sc.name, sc.title = "red-light-speeding", "Cross traffic runs a red light; the camera car is speeding"
    sc.a.speed = _const(22.4)
    return sc


STOP_CENTRE = -7.5 - 0.4 - SIZES["car"][0] / 2  # A's centre with its nose 0.4 m before the stop line (y = -7.5)


def _stop_sign(name: str, title: str, b_speed: Callable[[float], float], variant: str) -> Scenario:
    # A stops at its stop sign for 2 s, then pulls out; B comes from the left and hits A's left side.
    acc = 2.5
    t_imp = 4.5 + math.sqrt(2 * (-LANE_W / 2 - STOP_CENTRE) / acc)

    def a_speed(t: float) -> float:
        return 10.0 - 4.0 * t if t < 2.5 else (0.0 if t < 4.5 else acc * (t - 4.5))

    a = Actor("A", "car", "#3b82f6", Path2(LANE_W / 2, STOP_CENTRE - 12.5, math.pi / 2).line(400), a_speed)
    b = Actor("B", "suv", "#334155", Path2(-150.0, -LANE_W / 2, 0.0).line(400), b_speed)
    return Scenario(name, title, "intersection_stop_4way", "intersection_stop", 1, t_imp + 2.5, t_imp, a, b, 30, [],
                    "angle", {"A": "left_side", "B": "front"}, "B (did not stop at the stop sign, § 545.153)",
                    shift="B", variant=variant)  # fmt: skip


def stop_sign_runs() -> Scenario:
    return _stop_sign("stop-sign", "Cross traffic runs a stop sign", _const(12.0), "core")


def stop_sign_rolling() -> Scenario:
    # Borderline: B slows to 2.5 m/s (5.6 mph) at its stop sign but never stops.
    return _stop_sign("stop-sign-rolling", "Cross traffic rolls through a stop sign at walking pace",
                      _piece((0.0, 10.0), (2.0, 2.5)), "borderline")  # fmt: skip


def _rear_end_lead(name: str, title: str, b_path: Path2, variant: str) -> Scenario:
    sc = rear_end()
    sc.name, sc.title, sc.variant = name, title, variant
    sc.b.path = b_path
    return sc


def rear_end_weave() -> Scenario:
    # Near-miss for the lane-change rule: the lead car wanders 0.5 m and back within its lane before the rear-end.
    lane = LANE_W / 2 + LANE_W
    p = scurve(scurve(Path2(lane, 60.0, math.pi / 2).line(30), 0.5, 15), -0.5, 15).line(500)
    return _rear_end_lead("rear-end-weave", "Rear-end; the car ahead wanders within its lane", p, "near-miss")


def rear_end_drift() -> Scenario:
    # Near-miss for the lane-change rule: the lead car drifts 1.6 m left (0.44 of a lane) 2 s before the rear-end.
    lane = LANE_W / 2 + LANE_W
    p = scurve(Path2(lane, 60.0, math.pi / 2).line(40), 1.6, 15).line(500)
    return _rear_end_lead("rear-end-drift", "Rear-end; the car ahead drifts toward the next lane", p, "near-miss")


def rear_end_longer_gap() -> Scenario:
    # Borderline: A follows further back; B brakes very hard and A reacts late.
    sc = rear_end()
    sc.name, sc.title, sc.variant = "rear-end-longer-gap", "Rear-end from a longer following gap", "borderline"
    sc.b.speed = _ramp(2.6, 3.8, 20.0, 3.0)
    sc.a.speed = _ramp(4.1, 6.1, 20.0, 9.0)
    sc.t_impact, sc.duration = 5.6, 8.5
    return sc


def cut_in() -> Scenario:
    # B cuts into A's lane from the left lane ahead of A and is rear-ended: B's unsafe lane change.
    lane = LANE_W / 2 + LANE_W
    a = Actor("A", "car", "#3b82f6", Path2(lane, 0.0, math.pi / 2).line(500), _ramp(4.2, 5.5, 22.0, 14.0))
    b_path = scurve(Path2(LANE_W / 2, 40.0, math.pi / 2).line(40), -LANE_W, 30).line(500)
    b = Actor("B", "suv", "#e5e7eb", b_path, _const(16.0))
    return Scenario("cut-in", "A car cuts in front of the camera car", "straight_multilane", "multilane_road", 2, 8.0,
                    5.0, a, b, 45, [], "rear_end", {"A": "front", "B": "rear"},
                    "B (unsafe lane change, § 545.060)")  # fmt: skip


def lane_change_by_camera_car() -> Scenario:
    # The camera car A changes into B's lane right behind the slower B and rear-ends it.
    lane = LANE_W / 2 + LANE_W
    a_path = scurve(Path2(LANE_W / 2, 0.0, math.pi / 2).line(30), -LANE_W, 35).line(500)
    a = Actor("A", "car", "#3b82f6", a_path, _ramp(3.0, 4.2, 22.0, 15.0))
    b = Actor("B", "suv", "#334155", Path2(lane, 40.0, math.pi / 2).line(500), _const(14.0))
    return Scenario("lane-change-camera-car", "The camera car changes lanes behind a slower car",
                    "straight_multilane", "multilane_road", 2, 7.0, 4.4, a, b, 45, [], "rear_end",
                    {"A": "front", "B": "rear"}, "A (unsafe lane change, § 545.060)", shift="B")  # fmt: skip


def _two_lane(name: str, title: str, a_x: float, b_shift: float, itype: str, contact: dict, variant: str) -> Scenario:
    a = Actor("A", "car", "#3b82f6", Path2(a_x, 0.0, math.pi / 2).line(500), _const(15.6))
    b_path = scurve(Path2(-LANE_W / 2, 150.0, -math.pi / 2).line(20), b_shift, 40).line(400)
    b = Actor("B", "suv", "#e5e7eb", b_path, _const(15.6))
    return Scenario(name, title, "straight_multilane", "multilane_road", 1, 8.0, 5.0, a, b, 35, [], itype, contact,
                    "B (drove left of the centre line, § 545.051)", left_line="centre", variant=variant)  # fmt: skip


def head_on_over_centre() -> Scenario:
    # B drifts 2.4 m to its left on a two-lane road and hits A head-on (B's footprint 1.5 m over the line).
    return _two_lane("head-on", "Oncoming car crosses the centre line", LANE_W / 2, 2.4, "head_on",
                     {"A": "front", "B": "front"}, "core")  # fmt: skip


def centre_line_barely() -> Scenario:
    # Borderline: B's footprint is 0.75 m over the centre line when it sideswipes A (A is 0.6 m left in its lane).
    return _two_lane("centre-line-barely", "Oncoming car just over the centre line sideswipes the camera car",
                     LANE_W / 2 - 0.6, LANE_W / 2 - 0.2, "sideswipe", {"A": "left_side", "B": "left_side"},
                     "borderline")  # fmt: skip


def left_turn_demo() -> Scenario:
    """The site's left-turn demo (samples/demo/left-turn/): the core left turn hit later in B's turn. Chosen from the
    truth alone, before any pipeline run: with perfect tracks every left_turn() check clears by at least 0.5 m
    (tests/test_left_turn_demo.py). The core clip is hit so early in the turn that perfect tracks fail the half-lane
    check by 0.43 m. A demo only: never in make eval or the fault trials (they read samples/<name> and expanded/)."""
    sc = left_turn()
    sc.name, sc.title = "left-turn-demo", "Left turn across oncoming traffic, both on green"
    sc.t_impact, sc.duration = 5.6, 8.6
    sc.variant = "demo"
    return sc


DEMOS = {"left-turn": left_turn_demo}  # written to samples/demo/<name>/truth.json by --demo


SCENARIOS = {
    "left-turn": left_turn,
    "red-light": red_light,
    "rear-end": rear_end,
    "left-turn-camera-car": left_turn_by_camera_car,
    "left-turn-late": left_turn_late,
    "turn-barely-crosses": turn_barely_crosses,
    "red-light-camera-car": red_light_by_camera_car,
    "red-light-speeding": red_light_speeding,
    "stop-sign": stop_sign_runs,
    "stop-sign-rolling": stop_sign_rolling,
    "rear-end-weave": rear_end_weave,
    "rear-end-drift": rear_end_drift,
    "rear-end-longer-gap": rear_end_longer_gap,
    "cut-in": cut_in,
    "lane-change-camera-car": lane_change_by_camera_car,
    "head-on": head_on_over_centre,
    "centre-line-barely": centre_line_barely,
}
CORE = ("left-turn", "red-light", "rear-end")  # the three README samples (make eval)


def main(out_dir: Path, names: list[str] | None = None) -> None:
    for name, make in SCENARIOS.items():
        if names and name not in names:
            continue
        d = out_dir / name
        d.mkdir(parents=True, exist_ok=True)
        truth = simulate(make())
        (d / "truth.json").write_text(json.dumps(truth, indent=1))
        a = truth["vehicles"][0]
        print(
            f"{name}: A starts y={a['track'][0]['y']:.1f}, impact t={truth['impact']['t']} at {truth['impact']['pos']}"
        )


def write_demos(out_dir: Path) -> None:
    for name, make in DEMOS.items():
        d = out_dir / name
        d.mkdir(parents=True, exist_ok=True)
        truth = simulate(make())
        (d / "truth.json").write_text(json.dumps(truth, indent=1))
        print(f"demo/{name}: impact t={truth['impact']['t']} at {truth['impact']['pos']}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--demo"]:
        write_demos(ROOT / "samples" / "demo")
    else:
        main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "samples", sys.argv[2:] or None)
