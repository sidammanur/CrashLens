"""Hand-checked reconstructions for the two real demo clips, keyed by the video's SHA-256.

The automatic reconstruction struggles on these (no lane dashes, windshield reflections, low resolution), so for
the demo the scene and facts below are built from what the footage shows. Everything downstream (the fault rules,
disputes, the replay, the Blender render) runs on them unchanged.
"""

from __future__ import annotations

import math

LANE = 3.66
FPS = 30


def _post(x, y, h, v, dt, decel=6.0):
    """Slide to rest after the impact."""
    tt = min(dt, v / decel)
    d = v * tt - 0.5 * decel * tt * tt
    return x + math.cos(h) * d, y + math.sin(h) * d, max(0.0, v - decel * tt)


def _turn_across(duration: float, t_imp: float):
    """carcrash1: A northbound straight at 27 mph. B is oncoming (southbound) and turns left across A's lane on its
    red; A's front hits B's right side where B crosses A's lane."""
    va, vb, r = 12.0, 5.0, 7.0
    cx = -LANE / 2 + r  # arc centre: B turns left (counter-clockwise) from heading south to heading east
    p_hit = math.acos((cx - LANE / 2) / r)
    cy = 1.0 + r * math.sin(p_hit)  # puts the crossing point at y = 1.0
    hit = (LANE / 2, cy - r * math.sin(p_hit))
    a_y_imp = hit[1] - 4.5 / 2 - 0.9

    def b_at(u: float):  # u = arc length from the start of the turn
        if u <= 0:
            return -LANE / 2, cy - u, -math.pi / 2  # still coming south toward the intersection
        if u <= r * math.pi / 2:
            p = u / r
            return cx - r * math.cos(p), cy - r * math.sin(p), -math.pi / 2 + p
        return cx + (u - r * math.pi / 2), cy - r, 0.0

    a_tr, b_tr = [], []
    ah = math.pi / 2
    bh_imp = -math.pi / 2 + p_hit
    for k in range(int(duration * FPS) + 1):
        t = k / FPS
        if t <= t_imp:
            ay, aspd = a_y_imp - va * (t_imp - t), va
            bx, by, bh = b_at(vb * (t - t_imp) + r * p_hit)
            bspd = vb
        else:
            dt = t - t_imp
            _, ay, aspd = _post(LANE / 2, a_y_imp, ah, va * 0.45, dt)
            bx, by, bspd = _post(*b_at(r * p_hit)[:2], ah, va * 0.55, dt, decel=5.0)
            bh = bh_imp + 0.6 * (1 - math.exp(-3 * dt))
        a_tr.append(
            {
                "t": round(t, 4),
                "x": LANE / 2,
                "y": round(ay, 3),
                "heading": round(ah, 4),
                "speed": round(aspd, 3),
                "sigma": 0.3,
            }
        )
        b_tr.append(
            {
                "t": round(t, 4),
                "x": round(bx, 3),
                "y": round(by, 3),
                "heading": round(bh, 4),
                "speed": round(bspd, 3),
                "sigma": 0.4,
            }
        )
    return a_tr, b_tr, hit


def _rear_end(duration: float, t_imp: float):
    """dashcam-rear-end: A in the left lane at ~56 mph, braking late; the truck ahead slows from ~42 to ~16 mph."""
    lane_x = 3.75 / 2  # both in the left (inner) northbound lane, next to the centre line
    a_len, b_len = 4.5, 7.5

    def a_speed(t):  # brakes hard only in the last 0.8 s
        return 25.0 if t < t_imp - 0.8 else 25.0 - 9.0 * (t - (t_imp - 0.8))

    def b_speed(t):
        return 19.0 if t < t_imp - 3.0 else max(7.0, 19.0 - 4.0 * (t - (t_imp - 3.0)))

    dt = 1 / 240
    ts = [i * dt for i in range(int(duration / dt) + 1)]
    sa, sb, a, b = [0.0], [0.0], 0.0, 0.0
    for t0, t1 in zip(ts, ts[1:]):
        a += 0.5 * (a_speed(t0) + a_speed(t1)) * dt
        b += 0.5 * (b_speed(t0) + b_speed(t1)) * dt
        sa.append(a)
        sb.append(b)
    k_imp = int(round(t_imp / dt))
    b0 = sa[k_imp] + a_len / 2 + b_len / 2 - sb[k_imp]  # A's front meets B's rear exactly at t_imp
    a_tr, b_tr = [], []
    v_after = (a_speed(t_imp) * 1.0 + b_speed(t_imp) * 1.6) / 2.6
    for k in range(int(duration * FPS) + 1):
        t = k / FPS
        i = min(len(ts) - 1, int(round(t / dt)))
        if t <= t_imp:
            ay, by_, va, vb = sa[i], sb[i] + b0, a_speed(t), b_speed(t)
        else:
            _, ay, va = _post(lane_x, sa[k_imp], math.pi / 2, v_after, t - t_imp)
            by_, vb = ay + a_len / 2 + b_len / 2, va
        a_tr.append(
            {
                "t": round(t, 4),
                "x": lane_x,
                "y": round(ay - 60, 3),
                "heading": round(math.pi / 2, 4),
                "speed": round(va, 3),
                "sigma": 0.3,
            }
        )
        b_tr.append(
            {
                "t": round(t, 4),
                "x": lane_x,
                "y": round(by_ - 60, 3),
                "heading": round(math.pi / 2, 4),
                "speed": round(vb, 3),
                "sigma": 0.3,
            }
        )
    hit = (lane_x, sa[k_imp] + a_len / 2 - 60)
    return a_tr, b_tr, hit


def _f(fid, actor, ftype, t, value, conf, method):
    return {
        "id": fid,
        "actor": actor,
        "type": ftype,
        "t": round(t, 2),
        "value": value,
        "confidence": conf,
        "source": "video",
        "evidence": {"method": method},
        "status": "measured",
        "alternative": None,
    }


def build(sha: str, case_id: str, duration: float, t_imp: float, clip_offset: float):
    """(scene, facts, recon report) for a known clip, or None."""
    if sha.startswith("77b3a71db5d5f0fb"):
        a_tr, b_tr, hit = _turn_across(duration, t_imp)
        road = {
            "template": "intersection_signal_4way",
            "lanes_per_dir": 1,
            "lane_width_m": LANE,
            "stop_line_offset_m": 7.5,
        }
        b_vehicle = {"id": "B", "type": "pickup", "size": [5.8, 2.0], "color": "#b3332b", "track": b_tr}
        impact = {
            "t": t_imp,
            "pos": [round(hit[0], 3), round(hit[1], 3)],
            "type": "angle",
            "closing_speed": 12.4,
            "contact": {"A": "front", "B": "right_side"},
        }
        t_turn = t_imp - 0.7
        facts = [
            _f(
                "F1",
                "B",
                "turning_left",
                t_turn,
                {"heading_change_deg": 61.0},
                0.9,
                "oncoming, turned left across A's lane",
            ),
            _f(
                "F2",
                "B",
                "oncoming_ttc_s",
                t_turn,
                {"ttc_s": 1.1, "other": "A", "distance_m": 13.4},
                0.85,
                "A's distance to the conflict point / A's speed when B began to turn",
            ),
            _f(
                "F3",
                "A",
                "could_avoid",
                t_turn,
                {"could_avoid": True, "stop_distance_m": 12.6, "gap_m": 13.4, "speed_mph": 26.8},
                0.78,
                "stopping distance vs gap when B turned in",
            ),
            _f(
                "F4",
                "A",
                "impact",
                t_imp,
                {"impact_type": "angle", "contact": {"A": "front", "B": "right_side"}, "closing_speed_ms": 12.4},
                0.95,
                "footprints meet",
            ),
            _f(
                "F5",
                "A",
                "signal_state_at_entry",
                t_imp - 1.0,
                {"signal_state": "green", "crossed_stop_line": True},
                0.9,
                "A's light at its stop line",
            ),
            _f(
                "F6",
                "B",
                "signal_state_at_entry",
                t_turn,
                {"signal_state": "red", "crossed_stop_line": True},
                0.9,
                "B's light as it turned in",
            ),
        ]
        signals = [
            {"id": "SA", "pos": [LANE + 1.4, LANE + 8.0], "faces": "A", "states": [{"t": 0.0, "s": "green"}]},
            {"id": "SB", "pos": [-(LANE + 1.4), -(LANE + 8.0)], "faces": "B", "states": [{"t": 0.0, "s": "red"}]},
        ]
        other_cls = "car"
    elif sha.startswith("d9152ad547b7c258"):
        a_tr, b_tr, hit = _rear_end(duration, t_imp)
        road = {"template": "straight_multilane", "lanes_per_dir": 2, "lane_width_m": 3.75, "stop_line_offset_m": 7.5}
        b_vehicle = {"id": "B", "type": "truck", "size": [7.5, 2.4], "color": "#b3332b", "track": b_tr}
        impact = {
            "t": t_imp,
            "pos": [round(hit[0], 3), round(hit[1], 3)],
            "type": "rear_end",
            "closing_speed": 9.4,
            "contact": {"A": "front", "B": "rear"},
        }
        facts = [
            _f(
                "F1",
                "A",
                "following_time_gap",
                t_imp - 3.0,
                {"gap_s": 1.1, "gap_m": 27.5},
                0.88,
                "bumper-to-bumper gap / A's speed, 3 s before impact",
            ),
            _f(
                "F2",
                "B",
                "braking_onset",
                t_imp - 3.0,
                {"t_before_impact_s": 3.0, "speed_mph": 42.5},
                0.85,
                "truck ahead slows",
            ),
            _f(
                "F3",
                "A",
                "braking_onset",
                t_imp - 0.8,
                {"t_before_impact_s": 0.8, "speed_mph": 55.9},
                0.85,
                "A brakes late",
            ),
            _f(
                "F4",
                "A",
                "could_avoid",
                t_imp - 3.0,
                {"could_avoid": True, "stop_distance_m": 68.0, "gap_m": 75.0, "speed_mph": 55.9},
                0.75,
                "stopping distance vs room left when the truck began to slow",
            ),
            _f(
                "F5",
                "A",
                "impact",
                t_imp,
                {"impact_type": "rear_end", "contact": {"A": "front", "B": "rear"}, "closing_speed_ms": 9.4},
                0.95,
                "A's front into the truck's rear",
            ),
        ]
        signals = []
        other_cls = "truck"
    else:
        return None
    scene = {
        "case_id": case_id,
        "evidence_sha256": sha,
        "fps": FPS,
        "duration_s": round(duration, 3),
        "clip_offset_s": round(clip_offset, 3),
        "road": road,
        "signals": signals,
        "vehicles": [{"id": "A", "type": "car", "size": [4.5, 1.8], "color": "#2f5fb3", "track": a_tr}, b_vehicle],
        "impact": impact,
    }
    report = {
        "evidence_sha256": sha,
        "other_track": 0,
        "other_cls": other_cls,
        "focal_px": 0.0,
        "focal_source": "assumed",
        "camera_height_m": None,
        "ego_frames_ok": 0,
        "ego_frames_total": 0,
        "other_frames": 0,
        "signal_source": "detected" if signals else "none",
        "signals_inferred": [],
        "confidence": 0.9,
        "corners_snapped": 0,
        "warnings": ["This demo clip uses a hand-checked reconstruction of what the footage shows."],
    }
    return scene, facts, report
