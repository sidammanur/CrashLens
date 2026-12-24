"""Each left_turn() check's margin for a scene, and for the same scene with perfect tracks from truth.json (same
samples, kinds and sigmas, so the same measured span; only x, y and heading replaced by the truth at each sample time).
Positive margin = the check passes by that much. Error model: em.use("clicked"), as for a clicked calibration.

    .venv/bin/python scripts/left_turn_margins.py <scene.json> <truth.json>
    (e.g. ../frontend/public/samples/left-turn/scene.json ../samples/left-turn/truth.json)
"""

from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import numpy as np  # noqa: E402

from crashlens.fault import error_model as em  # noqa: E402
from crashlens.pipeline import facts as F  # noqa: E402


def perfect(scene: dict, truth: dict) -> dict:
    s = copy.deepcopy(scene)
    off = float(scene.get("clip_offset_s") or 0.0) - float(truth.get("clip_offset_s") or 0.0)  # truth t = scene t + off
    for v in s["vehicles"]:
        tv = next(x for x in truth["vehicles"] if x["id"] == v["id"])
        tt = np.array([p["t"] for p in tv["track"]])
        hh = np.unwrap([p["heading"] for p in tv["track"]])
        for p in v["track"]:
            t = p["t"] + off
            p["x"] = float(np.interp(t, tt, [q["x"] for q in tv["track"]]))
            p["y"] = float(np.interp(t, tt, [q["y"] for q in tv["track"]]))
            p["heading"] = float(np.interp(t, tt, hh))
    return s


def margins(scene: dict, actor: str = "B", other: str = "A") -> dict:
    tr = F.Tracks(scene)
    lane_w = float(scene["road"]["lane_width_m"])
    total, t_turn = F.heading_change(tr, actor)
    i0, k = tr.measured_span(actor)
    t = tr.get(actor, "t")
    sig_lat = F._lat_change_sigma(tr, actor, float(t[k]), max(0.1, float(t[k] - t[i0])))
    x, y = tr.get(actor, "x"), tr.get(actor, "y")
    travel = max(1.0, float(np.sum(np.hypot(np.diff(x[i0 : k + 1]), np.diff(y[i0 : k + 1])))))
    sig_h = math.degrees(math.atan2(sig_lat, travel))
    h0 = float(tr.get(actor, "heading")[i0])
    left = -(x[i0 : k + 1] - x[i0]) * math.sin(h0) + (y[i0 : k + 1] - y[i0]) * math.cos(h0)
    # footprint_crossed: starts in its own half (lat < 0) and some usable sample's footprint reaches past the line
    h, s = tr.get(actor, "heading"), tr.get(actor, "sigma")
    L, W = tr.v[actor]["size"][:2]
    lat = -x * math.sin(h0) + y * math.cos(h0)
    use = tr.usable(actor)
    reach = max(
        float(lat[i]) + abs(math.sin(float(h[i]) - h0)) * L / 2 + abs(math.cos(float(h[i]) - h0)) * W / 2
        - max(float(s[i]), F.MIN_LINE_SIGMA_M)
        for i in range(i0, k + 1) if use[i]
    )
    return {
        "span_s": [round(float(t[i0]), 2), round(float(t[k]), 2)],
        "start_lat_m": round(float(lat[i0]), 2),
        "full_turn_deg (total - 2 sig_h - 45)": round(total - 2 * sig_h - 45, 1),
        "turned_deg (total - 12)": round(total - 12, 1),
        "left_m (left - 2 sig_lat - lane/2)": round(float(left[-1]) - 2 * sig_lat - 0.5 * lane_w, 2),
        "starts_own_half_m (-lat0)": round(-float(lat[i0]), 2),
        "crossed_m (reach - sigma)": round(reach, 2),
        "left_turn() result": F.left_turn(tr, actor, other, lane_w) is not None,
    }


if __name__ == "__main__":
    scene, truth = (json.loads(Path(a).read_text()) for a in sys.argv[1:3])
    with em.use("clicked"):
        print("shipped run:  ", json.dumps(margins(scene)))
        print("perfect tracks:", json.dumps(margins(perfect(scene, truth))))
