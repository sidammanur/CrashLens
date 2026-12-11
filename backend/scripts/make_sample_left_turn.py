"""Generate the hand-authored sample case for the left-turn demo.

The spec (H0-H0.5) says to lock scene.json + facts by hand so every stage can be
built in parallel. This script produces physically consistent trajectories so
the sample scene agrees with the sample facts:

- A (camera car) northbound, straight, 18.33 m/s (41 mph) in a 35 mph zone.
- B southbound, slows, starts a left turn (toward east) at t=2.4 s, when A is
  2.6 s away, and is struck on its right side by A's front at t=5.0 s.

Coordinates: x = east (m), y = north (m), intersection centre at the origin.
Heading is math convention: atan2(vy, vx), radians.

Run:  backend/.venv/bin/python backend/scripts/make_sample_left_turn.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "fixtures" / "demo-left-turn"
SAMPLE_SHA = "9f2c4b1e7a6d5c3b2a1908f7e6d5c4b3a29180f7e6d5c4b3a2918f7e6d5c4b3a"

FPS = 10
DURATION = 7.0  # impact - 5 s .. impact + 2 s
T_IMPACT = 5.0
LANE_W = 3.66
A_X = LANE_W / 2  # centre of the northbound lane
B_X = -LANE_W / 2  # centre of the southbound lane
A_SPEED = 18.33  # m/s = 41 mph
A_Y_IMPACT = 2.4  # A's centre at impact
T_TURN = 2.4  # B starts turning
B_TURN_SPEED = 3.0  # m/s while turning
A_LEN = 4.5
B_LEN = 5.8


def a_state(t: float) -> tuple[float, float, float, float]:
    """Return x, y, heading, speed for A."""
    if t <= T_IMPACT:
        y = A_Y_IMPACT - A_SPEED * (T_IMPACT - t)
        return A_X, y, math.pi / 2, A_SPEED
    # post-impact: A and B move together (shared push), then rest
    push, speed, dt = _post_impact(t)
    return A_X + 0.3 * push, A_Y_IMPACT + push, math.pi / 2 - 0.08 * dt, speed


def _post_impact(t: float) -> tuple[float, float, float]:
    """Shared post-impact displacement (m), speed (m/s), and elapsed time (s)."""
    v0, t_rest = 4.0, 1.2
    dt = min(t - T_IMPACT, t_rest)
    push = v0 * dt - 0.5 * (v0 / t_rest) * dt * dt
    return push, max(0.0, v0 - (v0 / t_rest) * dt), dt


def _solve_radius() -> float:
    """Radius so B's centre reaches A's lane (x = A_X) at impact."""
    s = B_TURN_SPEED * (T_IMPACT - T_TURN)
    dx = A_X - B_X
    lo, hi = s / math.pi + 0.01, 200.0
    for _ in range(100):
        r = (lo + hi) / 2
        if r * (1 - math.cos(s / r)) > dx:
            lo = r
        else:
            hi = r
    return (lo + hi) / 2


R = _solve_radius()
TURN_ARC = B_TURN_SPEED * (T_IMPACT - T_TURN)
# B's centre at impact sits just ahead of A's front bumper (+ half B's width).
B_Y_IMPACT = A_Y_IMPACT + A_LEN / 2 + 1.0
B_TURN_START_Y = B_Y_IMPACT + R * math.sin(TURN_ARC / R)


def b_state(t: float) -> tuple[float, float, float, float]:
    """Return x, y, heading, speed for B."""
    if t <= T_TURN:
        # straight southbound, decelerating linearly from 7 m/s to the turn speed
        v0 = 7.0
        a = (v0 - B_TURN_SPEED) / T_TURN
        dt = T_TURN - t
        dist = B_TURN_SPEED * dt + 0.5 * a * dt * dt
        return B_X, B_TURN_START_Y + dist, -math.pi / 2, B_TURN_SPEED + a * dt
    s = B_TURN_SPEED * (min(t, T_IMPACT) - T_TURN)
    phi = s / R
    x = (B_X + R) - R * math.cos(phi)
    y = B_TURN_START_Y - R * math.sin(phi)
    heading = -math.pi / 2 + phi
    if t <= T_IMPACT:
        return x, y, heading, B_TURN_SPEED
    # post-impact: pushed north along A's direction, then rest
    push, speed, dt = _post_impact(t)
    return x + 0.3 * push, y + push, heading + 0.25 * dt, speed


def sigma(x: float, y: float, cam: tuple[float, float]) -> float:
    """Position uncertainty grows with Z^2 (spec 3.4)."""
    z = math.hypot(x - cam[0], y - cam[1])
    return round(0.15 + 0.00035 * z * z, 3)


def build_scene() -> dict:
    steps = int(round(DURATION * FPS)) + 1
    a_track, b_track = [], []
    for i in range(steps):
        t = round(i / FPS, 2)
        ax, ay, ah, av = a_state(t)
        bx, by, bh, bv = b_state(t)
        a_track.append(
            {"t": t, "x": round(ax, 3), "y": round(ay, 3), "heading": round(ah, 4), "speed": round(av, 3), "sigma": 0.2}
        )
        b_track.append(
            {
                "t": t,
                "x": round(bx, 3),
                "y": round(by, 3),
                "heading": round(bh, 4),
                "speed": round(bv, 3),
                "sigma": sigma(bx, by, (ax, ay)),
            }
        )
    return {
        "case_id": "demo-left-turn",
        "evidence_sha256": SAMPLE_SHA,
        "fps": FPS,
        "duration_s": DURATION,
        "clip_offset_s": 0.0,
        "road": {
            "template": "intersection_signal_4way",
            "lanes_per_dir": 1,
            "lane_width_m": LANE_W,
            "stop_line_offset_m": 7.5,
        },
        "signals": [
            {"id": "L1", "pos": [5.5, -8.5], "faces": "A", "states": [{"t": 0.0, "s": "green"}]},
            {"id": "L2", "pos": [-5.5, 8.5], "faces": "B", "states": [{"t": 0.0, "s": "green"}]},
        ],
        "vehicles": [
            {"id": "A", "type": "car", "size": [A_LEN, 1.8], "color": "#3b82f6", "track": a_track},
            {"id": "B", "type": "pickup", "size": [B_LEN, 2.0], "color": "#ef4444", "track": b_track},
        ],
        "impact": {
            "t": T_IMPACT,
            "pos": [round(A_X, 2), round(A_Y_IMPACT + A_LEN / 2, 2)],
            "type": "angle",
            "closing_speed": 13.1,
            "contact": {"A": "front", "B": "right_side"},
        },
    }


FACTS = [
    {
        "id": "F1",
        "actor": "A",
        "type": "speed_over_limit",
        "t": 4.0,
        "value": {"speed_mph": 41.0, "limit_mph": 35.0, "over_mph": 6.0},
        "confidence": 0.9,
        "source": "video",
        "evidence": {"frames": [38, 39, 40, 41, 42]},
    },
    {
        "id": "F2",
        "actor": "B",
        "type": "turning_left",
        "t": 2.4,
        "value": {"heading_change_deg": 74.0},
        "confidence": 0.92,
        "source": "video",
        "evidence": {"frames": [24, 30, 36, 42, 48]},
    },
    {
        "id": "F3",
        "actor": "B",
        "type": "oncoming_ttc_s",
        "t": 2.4,
        "value": {"ttc_s": 2.6, "other": "A"},
        "confidence": 0.85,
        "source": "video",
        "evidence": {"frames": [23, 24, 25]},
    },
    {
        "id": "F4",
        "actor": "B",
        "type": "signal_state_at_entry",
        "t": 2.1,
        "value": {"signal_state": "green"},
        "confidence": 0.8,
        "source": "video",
        "evidence": {"frames": [20, 21, 22]},
    },
    {
        "id": "F5",
        "actor": "A",
        "type": "signal_state_at_entry",
        "t": 4.6,
        "value": {"signal_state": "green"},
        "confidence": 0.88,
        "source": "video",
        "evidence": {"frames": [45, 46, 47]},
    },
    {
        "id": "F6",
        "actor": "A",
        "type": "could_avoid",
        "t": 2.4,
        "value": {"could_avoid": False, "stop_distance_m": 51.5, "gap_m": 47.6},
        "confidence": 0.7,
        "source": "video",
        "evidence": {"frames": [24]},
    },
    {
        "id": "F7",
        "actor": "A",
        "type": "impact",
        "t": 5.0,
        "value": {"impact_type": "angle", "contact": {"A": "front", "B": "right_side"}, "closing_speed_ms": 13.1},
        "confidence": 0.9,
        "source": "video",
        "evidence": {"frames": [49, 50, 51]},
    },
]

CASE = {
    "case_id": "demo-left-turn",
    "evidence_sha256": SAMPLE_SHA,
    "received_at": "2026-11-21T15:02:11Z",
    "location_type": "intersection_signal",
    "user_vehicle": "A",
    "description": "I was going straight on green, they turned left in front of me.",
    "posted_limit_mph": 35,
    "weather": "clear",
    "surface": "dry",
    "sample": True,
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "scene.json").write_text(json.dumps(build_scene(), indent=1) + "\n")
    (OUT / "facts.json").write_text(json.dumps(FACTS, indent=1) + "\n")
    (OUT / "case.json").write_text(json.dumps(CASE, indent=1) + "\n")
    print(f"wrote {OUT}  (turn radius {R:.2f} m, B turn starts at y={B_TURN_START_Y:.2f})")


if __name__ == "__main__":
    main()
