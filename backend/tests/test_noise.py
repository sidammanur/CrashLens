"""Real-world error model and scene perturbation for the fault-layer noise sweep (synthetic inputs only)."""

from __future__ import annotations

import copy
import math

import numpy as np
import pytest

from crashlens.evaluation import noise


def _pairs():
    """Two sequences: seq a reads 1 m long and 0.2 m right of the truth at ~15 m; seq b reads 3 m long."""
    out = []
    for seq, bl in (("a", 1.0), ("b", 3.0)):
        for k in range(40):
            wob = 0.1 * math.sin(k)
            out.append(
                {
                    "seq": seq,
                    "gt_track": 1,
                    "k": k,
                    "gt": [0.0, 15.0],
                    "est": [0.2 + wob, 15.0 + bl + wob],
                    "gt_speed": 10.0,
                    "est_speed": 10.5 + wob,
                    "age": 20,
                }
            )
    return out


def test_model_separates_per_sequence_bias_from_frame_noise():
    ego = {"a": (np.full(30, 10.5), np.full(30, 10.0)), "b": (np.full(30, 9.0), np.full(30, 10.0))}
    m = noise.model_from_pairs(_pairs(), ego)
    b = next(x for x in m["position"] if x["range"] == "10-20 m")
    assert b["long_bias"] == pytest.approx({"a": 1.0, "b": 3.0}, abs=0.05)
    assert b["lat_bias"] == pytest.approx({"a": 0.2, "b": 0.2}, abs=0.05)
    assert 0.03 < b["long_sd"] < 0.15  # the wobble, not the 2 m spread between sequences
    assert m["ego_speed_rel_bias"] == pytest.approx({"a": 0.05, "b": -0.1})
    assert m["other_speed_bias"] == pytest.approx({"a": 0.5, "b": 0.5}, abs=0.05)
    assert m["seqs"] == ["a", "b"]
    assert -1 < m["rho"] < 1


def _scene():
    t = [round(0.1 * k, 1) for k in range(30)]
    a = [
        {"t": s, "x": 0.0, "y": 10 * s, "heading": math.pi / 2, "speed": 10.0, "sigma": 0.2, "kind": "measured"}
        for s in t
    ]
    b = [
        {"t": s, "x": 0.0, "y": 25.0, "heading": -math.pi / 2, "speed": 5.0, "sigma": 0.4, "kind": "measured"}
        for s in t
    ]
    return {"fps": 10, "impact": {"t": 2.5}, "vehicles": [{"id": "A", "track": a}, {"id": "B", "track": b}]}


def _bias_only_model(long_b=2.0, lat_b=-0.5):
    pos = [
        {"range": name, "long_bias": {"s": long_b}, "lat_bias": {"s": lat_b}, "long_sd": 0.0, "lat_sd": 0.0}
        for _, _, name in noise.BUCKETS
    ]
    return {"seqs": ["s"], "position": pos, "other_speed_bias": {"s": 1.0}, "other_speed_sd": 0.0,
            "ego_speed_rel_bias": {"s": 0.1}, "ego_speed_rel_sd": 0.0, "rho": 0.0}  # fmt: skip


def test_scale_zero_leaves_the_scene_alone():
    s = _scene()
    out = noise.perturb(s, _bias_only_model(), 0.0, np.random.default_rng(0))
    assert out == s and out is not s


def test_bias_moves_b_in_a_frame_and_scales_speeds():
    s = _scene()
    before = copy.deepcopy(s)
    out = noise.perturb(s, _bias_only_model(), 1.0, np.random.default_rng(0))
    assert s == before  # the input is not modified
    a0, b0 = out["vehicles"][0]["track"][0], out["vehicles"][1]["track"][0]
    # A heads north (+y): "forward" is +y, "right" is +x. B moves 2 m further ahead and 0.5 m left.
    assert b0["y"] == pytest.approx(27.0) and b0["x"] == pytest.approx(-0.5)
    assert b0["speed"] == pytest.approx(6.0) and a0["speed"] == pytest.approx(11.0)
    assert b0["sigma"] == 0.4  # the app's own uncertainty is not told about the injected error
    # After the impact nothing is perturbed (that part of the track is the post-impact model).
    late = out["vehicles"][1]["track"][-1]
    assert late["y"] == 25.0 and late["speed"] == 5.0


def test_smooth_model_varies_the_bias_continuously_with_distance_and_the_harsh_one_jumps_at_band_edges():
    """Owner: the smooth model's bias varies smoothly with distance (interpolated between band centres); the
    band-jumping model stays as the harsh stress test."""
    m = _bias_only_model()
    for b, lat in zip(m["position"], (0.0, 2.0, 2.0, 2.0)):
        b["lat_bias"] = {"s": lat}
        b["long_bias"] = {"s": 0.0}
    sc = _scene()
    ta, tb = sc["vehicles"][0]["track"], sc["vehicles"][1]["track"]
    sc["vehicles"][1]["track"] = [dict(p, y=a["y"] + r) for p, a, r in zip(tb[:2], ta[:2], (9.9, 10.1))]
    rng = np.random.default_rng(0)

    def shifts(smooth: bool) -> list[float]:  # A heads north, so its right is +x: a lateral bias moves B along x
        return [q["x"] for q in noise.perturb(sc, m, 1.0, rng, smooth=smooth)["vehicles"][1]["track"]]

    harsh, smooth = shifts(False), shifts(True)
    assert harsh == pytest.approx([0.0, 2.0])  # jumps at 10 m
    assert smooth == pytest.approx([0.98, 1.02])  # between the 5 m (0) and 15 m (2) centres


def test_lane_positions_get_the_measured_lane_error_only_from_bands_with_enough_samples():
    from crashlens.fault import error_model as em

    sc = _scene()
    for v in sc["vehicles"]:
        for p in v["track"]:
            p["lane"] = 0.5
    m = _bias_only_model()
    thin = {"bands": [{"range": "10-20 m", "centre_m": 15.0, "n": 5, "sd": 0.2, "bias_rms": 0.0, "total": 0.2,
                       "bias_by_log": {}}], "rho_per_frame": 0.0}  # fmt: skip
    out = noise.perturb(sc, m, 1.0, np.random.default_rng(0), lane_model=thin)
    assert all(p["lane"] == 0.5 for p in out["vehicles"][1]["track"])
    ok = {
        "bands": [dict(thin["bands"][0], n=em.MIN_LANE_SAMPLES, bias_by_log={"x": 0.3}, sd=0.0)],
        "rho_per_frame": 0.0,
    }
    out = noise.perturb(sc, m, 1.0, np.random.default_rng(0), lane_model=ok)
    assert [p["lane"] for p in out["vehicles"][1]["track"] if p["t"] <= 2.5] == pytest.approx([0.8] * 26)
