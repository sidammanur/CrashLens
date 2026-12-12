"""Measured real-world error, injected into reconstructed crash scenes to test the fault layer under it.

model_from_pairs() turns the scored pairs of the real-world evaluation (realworld / scripts/eval_real.py) into an
error model with two parts per quantity, because calibration error is systematic within a clip:
  * a per-clip bias: each sequence's median error, keyed by sequence; a trial draws one sequence and uses its
    biases for every quantity (one clip's calibration error moves them together), and
  * frame-to-frame noise: the pooled SD of the residuals around each sequence's median, with the lag-1
    autocorrelation (rho, per 0.1 s) measured on consecutive frames of the same matched vehicle.
Quantities: the other vehicle's longitudinal and lateral position error in the camera car's frame (by range
bucket), its speed error (m/s), and the camera car's relative speed error.

perturb() applies one draw of that model, times a scale factor, to a scene (the app's scene.json): B moves in A's
frame, B's speed shifts, A's speed is scaled; only samples up to the impact (afterwards the track is the
post-impact model). The tracks' sigma fields are left alone: the app is not told about the extra error, so the
fault layer's own uncertainty handling is what's being tested.
"""

from __future__ import annotations

import copy
import math
from collections import defaultdict

import numpy as np

from .realworld import BUCKETS, SPEED_WARMUP

MIN_PCT_SPEED = 2.0  # m/s: relative ego-speed error only where the truth is at least this


def _bias_and_resid(groups: dict[str, list[float]]) -> tuple[dict[str, float], float, int]:
    """Per-sequence median (sequences with at least 5 values) and the pooled SD of the residuals around it."""
    bias, resid = {}, []
    for seq, vals in groups.items():
        if len(vals) < 5:
            continue
        med = float(np.median(vals))
        bias[seq] = med
        resid += [v - med for v in vals]
    return bias, float(np.std(resid)) if resid else 0.0, len(resid)


def _rho(pairs: list[dict], key) -> float:
    """Lag-1 autocorrelation of the residual (error minus its sequence median) over consecutive frames."""
    by_seq: dict[str, list[float]] = defaultdict(list)
    for p in pairs:
        by_seq[p["seq"]].append(key(p))
    med = {s: float(np.median(v)) for s, v in by_seq.items()}
    runs: dict[tuple, dict[int, float]] = defaultdict(dict)
    for p in pairs:
        runs[(p["seq"], p["gt_track"])][p["k"]] = key(p) - med[p["seq"]]
    x0, x1 = [], []
    for r in runs.values():
        for k, v in r.items():
            if k + 1 in r:
                x0.append(v)
                x1.append(r[k + 1])
    if len(x0) < 10 or np.std(x0) == 0 or np.std(x1) == 0:
        return 0.0
    return float(np.corrcoef(x0, x1)[0, 1])


def model_from_pairs(pairs: list[dict], ego: dict[str, tuple[np.ndarray, np.ndarray]]) -> dict:
    """pairs: scored pairs (seq, gt_track, k, gt, est, gt_speed, est_speed, age); ego: seq -> (estimate, truth)."""
    position = []
    for lo, hi, name in BUCKETS:
        sel = [p for p in pairs if lo <= math.hypot(*p["gt"]) < hi]
        lg: dict[str, list[float]] = defaultdict(list)
        lt: dict[str, list[float]] = defaultdict(list)
        for p in sel:
            lg[p["seq"]].append(p["est"][1] - p["gt"][1])
            lt[p["seq"]].append(p["est"][0] - p["gt"][0])
        lb, lsd, n = _bias_and_resid(lg)
        tb, tsd, _ = _bias_and_resid(lt)
        position.append({"range": name, "n": n, "long_bias": lb, "long_sd": lsd, "lat_bias": tb, "lat_sd": tsd})
    sp: dict[str, list[float]] = defaultdict(list)
    for p in pairs:
        if p.get("gt_speed") is not None and p.get("age", 0) >= SPEED_WARMUP:
            sp[p["seq"]].append(p["est_speed"] - p["gt_speed"])
    sb, ssd, sn = _bias_and_resid(sp)
    rel: dict[str, list[float]] = {}
    for s, (est, truth) in ego.items():
        est, truth = np.asarray(est, float), np.asarray(truth, float)
        m = truth >= MIN_PCT_SPEED
        rel[s] = list((est[m] - truth[m]) / truth[m])
    eb, esd, en = _bias_and_resid(rel)
    seqs = sorted(set(sb) | set(eb) | {s for b in position for s in b["long_bias"]})
    return {
        "seqs": seqs,
        "position": position,
        "other_speed_bias": sb,
        "other_speed_sd": ssd,
        "other_speed_n": sn,
        "ego_speed_rel_bias": eb,
        "ego_speed_rel_sd": esd,
        "ego_speed_n": en,
        "rho": _rho(pairs, lambda p: p["est"][1] - p["gt"][1]),
    }


def _bucket(model: dict, r: float) -> dict:
    for (lo, hi, name), b in zip(BUCKETS, model["position"]):
        if lo <= r < hi:
            return b
    return model["position"][-1]


def _ar1(n: int, rho: float, rng: np.random.Generator) -> np.ndarray:
    z = np.empty(n)
    z[0] = rng.normal()
    s = math.sqrt(max(0.0, 1 - rho * rho))
    for k in range(1, n):
        z[k] = rho * z[k - 1] + s * rng.normal()
    return z


def _bias(vals: dict[str, float], seq: str, rng: np.random.Generator) -> float:
    """The drawn sequence's bias; if it has none for this quantity, another sequence's (drawn at random)."""
    if seq in vals:
        return float(vals[seq])
    return float(list(vals.values())[rng.integers(len(vals))]) if vals else 0.0


CENTRES_M = (5.0, 15.0, 30.0, 50.0)  # the BUCKETS' representative distances, for the smooth model


def perturb(
    scene: dict,
    model: dict,
    scale: float,
    rng: np.random.Generator,
    smooth: bool = False,
    lane_model: dict | None = None,
) -> dict:
    """B's positions and both speeds with the measured error injected (one drawn sequence's biases + AR(1) noise).

    smooth=False (the harsh stress test): bias and SD jump at the distance-band edges (10, 20, 40 m).
    smooth=True: they vary continuously with distance, interpolated between the band centres (held beyond them)."""
    out = copy.deepcopy(scene)
    if scale == 0:
        return out
    va = next(v for v in out["vehicles"] if v["id"] == "A")
    vb = next(v for v in out["vehicles"] if v["id"] == "B")
    t_imp = float(out["impact"]["t"])
    a_by_t = {round(p["t"], 3): p for p in va["track"]}
    rho = float(model.get("rho", 0.0))
    # One clip = one sequence's biases for every quantity.
    seqs = model.get("seqs") or [""]
    seq = seqs[int(rng.integers(len(seqs)))]
    biases = {b["range"]: (_bias(b["long_bias"], seq, rng), _bias(b["lat_bias"], seq, rng)) for b in model["position"]}
    sb = _bias(model["other_speed_bias"], seq, rng)
    eb = _bias(model["ego_speed_rel_bias"], seq, rng)
    n = max(len(va["track"]), len(vb["track"]))
    zl, zt, zs, ze = (_ar1(n, rho, rng) for _ in range(4))
    for k, p in enumerate(va["track"]):
        if p["t"] <= t_imp:
            p["speed"] = max(0.0, p["speed"] * (1 + scale * (eb + model["ego_speed_rel_sd"] * ze[k])))
    for k, p in enumerate(vb["track"]):
        if p["t"] > t_imp:
            continue
        a = a_by_t.get(round(p["t"], 3))
        if a is None:
            continue
        h = a["heading"]
        fwd, right = np.array([math.cos(h), math.sin(h)]), np.array([math.sin(h), -math.cos(h)])
        rel = np.array([p["x"] - a["x"], p["y"] - a["y"]])
        r = float(np.hypot(*rel))
        if smooth:
            pos = model["position"]

            def at(vals: list[float]) -> float:
                return float(np.interp(r, CENTRES_M[: len(vals)], vals))

            lb, tb = at([biases[b["range"]][0] for b in pos]), at([biases[b["range"]][1] for b in pos])
            lsd, tsd = at([b["long_sd"] for b in pos]), at([b["lat_sd"] for b in pos])
        else:
            b = _bucket(model, r)
            (lb, tb), lsd, tsd = biases[b["range"]], b["long_sd"], b["lat_sd"]
        dlong = scale * (lb + lsd * zl[k])
        dlat = scale * (tb + tsd * zt[k])
        p["x"], p["y"] = (float(v) for v in np.array([p["x"], p["y"]]) + dlong * fwd + dlat * right)
        p["speed"] = max(0.0, p["speed"] + scale * (sb + model["other_speed_sd"] * zs[k]))
    _perturb_lane(out, lane_model, scale, rng, a_by_t, t_imp)
    return out


def _perturb_lane(out: dict, lane_model: dict | None, scale: float, rng, a_by_t: dict, t_imp: float) -> None:
    """Lane-relative positions (`lane`) get the lane-relative error measured on AV2 (one drawn log's bias + AR(1)
    frame noise, by range), only from bands with enough measured samples; the world error never touches them."""
    from ..fault.error_model import MIN_LANE_SAMPLES

    bands = [
        b for b in (lane_model or {}).get("bands", []) if b.get("sd") is not None and b.get("n", 0) >= MIN_LANE_SAMPLES
    ]
    if not bands:
        return
    centres = [b["centre_m"] for b in bands]
    logs = sorted(set().union(*(b.get("bias_by_log", {}) for b in bands)))
    lg = logs[int(rng.integers(len(logs)))] if logs else None
    biases = [b.get("bias_by_log", {}).get(lg, 0.0) for b in bands]
    sds = [b["sd"] for b in bands]
    rho = float(lane_model.get("rho_per_frame", 0.0))
    for v in out["vehicles"]:
        tr = v["track"]
        z = _ar1(len(tr), rho, rng)
        for k, p in enumerate(tr):
            if p.get("lane") is None or p["t"] > t_imp:
                continue
            a = a_by_t.get(round(p["t"], 3))
            r = 0.0 if v["id"] == "A" or a is None else float(np.hypot(p["x"] - a["x"], p["y"] - a["y"]))
            p["lane"] = float(p["lane"] + scale * (np.interp(r, centres, biases) + np.interp(r, centres, sds) * z[k]))
