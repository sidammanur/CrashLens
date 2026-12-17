"""Physically implausible speeds (owner's case 7f7b78ccebb1: "B · 266 mph" for a van) are never shown as measured or
used in facts. Each vehicle type has a top speed and peak acceleration / deceleration (vehicle_types.yaml); a sample
beyond them, or a position jump between consecutive samples faster than the top speed, is marked "unreliable"."""

from __future__ import annotations

import math

import pytest

from crashlens import vehicles as V
from crashlens.pipeline import facts as F
from crashlens.pipeline import plausibility as P

FPS = 30
MPH = 2.23694


def _track(speeds: list[float], kind: str = "measured", jump_at: tuple[int, ...] = ()) -> list[dict]:
    """Straight north at the given speeds (m/s), 30 samples/s; positions integrate the speeds, except at jump_at,
    where the position leaps forward as a broken detection does."""
    out, y = [], 0.0
    for i, v in enumerate(speeds):
        if i:
            y += speeds[i - 1] / FPS
        if i in jump_at:
            y += 4.0  # a 4 m leap in 1/30 s = 120 m/s
        out.append({"t": round(i / FPS, 4), "x": 0.0, "y": round(y, 3), "heading": math.pi / 2, "speed": v,
                    "sigma": 0.3, "kind": kind})  # fmt: skip
    return out


def test_every_type_has_plausibility_limits_from_the_config():
    for tid, t in V.TYPES.items():
        assert 10 < t.max_speed_ms < 100, tid
        assert 0 < t.max_accel_ms2 <= 15 and 0 < t.max_decel_ms2 <= 15, tid
    assert V.get("semi_trailer").max_speed_ms < V.get("compact_sedan").max_speed_ms
    assert V.get("motorcycle").max_speed_ms >= V.get("compact_sedan").max_speed_ms


def test_a_266_mph_spike_is_marked_unreliable():
    speeds = [15.0] * 60
    speeds[30:33] = [119.0, 119.0, 119.0]  # 266 mph for 0.1 s
    tr = _track(speeds, jump_at=(30, 31, 32))
    marked, info = P.mark_unreliable(tr, V.get("van"), t_impact=10.0)
    kinds = [p["kind"] for p in marked]
    assert all(k == "unreliable" for k in kinds[30:33])
    assert kinds[:25].count("unreliable") == 0 and kinds[40:].count("unreliable") == 0
    assert info["max_speed_mph"] == pytest.approx(119.0 * MPH, abs=0.5)
    assert "van" in info["reason"].lower()


def test_an_impossible_acceleration_is_marked_unreliable():
    # 10 -> 30 m/s in 0.2 s (100 m/s^2, ~10 g) at speeds a sedan can reach: only the acceleration is impossible
    speeds = [10.0] * 30 + [10.0 + 20.0 * k / 6 for k in range(1, 7)] + [30.0] * 30
    marked, info = P.mark_unreliable(_track(speeds), V.get("compact_sedan"), t_impact=10.0)
    bad = [i for i, p in enumerate(marked) if p["kind"] == "unreliable"]
    assert bad and 24 <= min(bad) and max(bad) <= 40  # the ramp at 30-36, give or take the 0.3 s window
    assert info["max_accel_ms2"] > V.get("compact_sedan").max_accel_ms2


def test_a_plausible_track_is_left_alone():
    speeds = [15.0 + 3.0 * math.sin(i / 10) for i in range(90)]  # gentle speed changes, under 1 m/s^2
    marked, info = P.mark_unreliable(_track(speeds), V.get("compact_sedan"), t_impact=10.0)
    assert all(p["kind"] == "measured" for p in marked) and info["count"] == 0


def test_after_the_impact_the_modelled_slide_is_not_judged():
    speeds = [15.0] * 30 + [0.0] * 30  # the collision stops it instantly: allowed after the impact
    marked, _ = P.mark_unreliable(_track(speeds), V.get("compact_sedan"), t_impact=29 / FPS)
    assert all(p["kind"] != "unreliable" for p in marked)


def _scene(b_track: list[dict]) -> dict:
    a = _track([15.0] * len(b_track))
    return {"fps": FPS, "impact": {"t": b_track[-1]["t"]}, "road": {}, "signals": [],
            "vehicles": [{"id": "A", "type": "compact_sedan", "size": [4.5, 1.8], "track": a},
                         {"id": "B", "type": "van", "size": [5.1, 2.0], "track": b_track}]}  # fmt: skip


def test_facts_never_use_unreliable_samples():
    speeds = [15.0] * 90
    speeds[60:66] = [119.0] * 6
    marked, _ = P.mark_unreliable(_track(speeds, jump_at=tuple(range(60, 66))), V.get("van"), t_impact=10.0)
    tr = F.Tracks(_scene(marked))
    assert not tr.usable("B")[60:66].any()
    _, _, mph = F.pre_impact_speed_mph(tr, "B")
    assert mph is not None and mph == pytest.approx(15.0 * MPH, abs=0.5)  # the spike is not in the mean
    k = tr.kinds("B", 1.9, 2.3)
    assert k["unreliable"] >= 6  # the spike, and the samples braking / accelerating into and out of it


def test_the_collision_onset_and_frame_noise_are_not_implausible():
    """The last 0.3 s before contact (jolted frames, the collision's own deceleration starting) is not judged for
    acceleration, and a one-frame wobble in a measured speed is noise, not motion; the speed and jump checks still
    apply right up to the impact."""
    speeds = [15.0] * 60 + [15.0 - 0.8 * k for k in range(1, 9)]  # 24 m/s^2 in the last 0.27 s before contact
    t_imp = (len(speeds) - 1) / FPS
    marked, info = P.mark_unreliable(_track(speeds), V.get("compact_sedan"), t_impact=t_imp)
    assert info["count"] == 0
    wobble = [15.0] * 60
    wobble[30] = 15.6  # one sample 0.6 m/s off: 18 m/s^2 sample to sample, ~2 m/s^2 over 0.3 s
    marked, info = P.mark_unreliable(_track(wobble), V.get("van"), t_impact=10.0)
    assert info["count"] == 0
    spike = [15.0] * 60 + [119.0] * 3  # the speed limit still applies at the impact
    tr = _track(spike)
    marked, info = P.mark_unreliable(tr, V.get("van"), t_impact=tr[-1]["t"])
    assert info["count"] >= 3
