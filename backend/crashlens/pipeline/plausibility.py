"""Physical plausibility of a reconstructed track. A sample before the impact is "unreliable" if its speed exceeds the
vehicle type's top speed, if the speed changes faster than the type can accelerate or brake, or if the position jumps
from the previous sample faster than the top speed (a broken detection or a calibration far off). Unreliable samples
are never used in a fact (facts.Tracks.usable / only_measured), are shown as "speed unreliable here", and lower the
reconstruction's confidence. Limits: vehicle_types.yaml (max_speed_ms, max_accel_ms2, max_decel_ms2).

After the impact the motion is a modelled slide, not measured, and is not judged."""

from __future__ import annotations

import math
from typing import Any

MPH = 2.23694
ACCEL_WINDOW_S = 0.3  # speed change measured over this span (3 analysis frames at 10 fps): a one-frame wobble in a
# measured speed is noise, a sustained change is motion
CONTACT_S = 0.3  # the last 0.3 s before contact (jolted frames, the collision's own deceleration starting) isn't judged
# for acceleration; speed and jumps still are


def mark_unreliable(track: list[dict], vtype: Any, t_impact: float) -> tuple[list[dict], dict]:
    """(a copy of the track with implausible samples' kind set to "unreliable", a summary). vtype: a
    vehicles.VehicleType (max_speed_ms, max_accel_ms2, max_decel_ms2, label)."""
    n = len(track)
    bad = [False] * n
    worst_speed = 0.0
    worst_jump = 0.0
    worst_accel = 0.0
    reasons: set[str] = set()
    pre = [i for i, p in enumerate(track) if p["t"] <= t_impact + 1e-9]
    for i in pre:
        p = track[i]
        if p["speed"] > vtype.max_speed_ms:
            bad[i] = True
            reasons.add("speed")
        worst_speed = max(worst_speed, p["speed"])
        if i > 0:
            q = track[i - 1]
            dt = p["t"] - q["t"]
            if dt > 1e-6:
                jump = math.hypot(p["x"] - q["x"], p["y"] - q["y"]) / dt
                if jump > vtype.max_speed_ms:
                    bad[i] = True
                    reasons.add("jump")
                worst_jump = max(worst_jump, jump)
        # acceleration over ACCEL_WINDOW_S centred on the sample (both neighbours inside the pre-impact span)
        j0 = next((j for j in range(i, -1, -1) if p["t"] - track[j]["t"] >= ACCEL_WINDOW_S / 2 - 1e-9), None)
        j1 = next((j for j in range(i, n) if track[j]["t"] - p["t"] >= ACCEL_WINDOW_S / 2 - 1e-9), None)
        if j0 is not None and j1 is not None and track[j1]["t"] <= t_impact - CONTACT_S + 1e-9:
            a = (track[j1]["speed"] - track[j0]["speed"]) / (track[j1]["t"] - track[j0]["t"])
            limit = vtype.max_accel_ms2 if a > 0 else vtype.max_decel_ms2
            worst_accel = max(worst_accel, abs(a))
            if abs(a) > limit:
                bad[i] = True
                reasons.add("acceleration" if a > 0 else "deceleration")
    out = [dict(p, kind="unreliable") if b else dict(p) for p, b in zip(track, bad)]
    ts = [p["t"] for p, b in zip(track, bad) if b]
    label = getattr(vtype, "label", "vehicle").lower()
    what = {
        "speed": f"faster than a {label} can go",
        "jump": "jumping between samples faster than it can go",
        "acceleration": f"accelerating harder than a {label} can",
        "deceleration": f"braking harder than a {label} can",
    }
    info = {
        "count": len(ts),
        "t_range": [round(min(ts), 3), round(max(ts), 3)] if ts else None,
        "max_speed_mph": round(worst_speed * MPH, 1),  # the highest speed the track itself carries
        "max_jump_mph": round(worst_jump * MPH, 1),  # the fastest position change between consecutive samples
        "max_accel_ms2": round(worst_accel, 1),
        "reason": "; ".join(what[r] for r in sorted(reasons)),
    }
    return out, info
