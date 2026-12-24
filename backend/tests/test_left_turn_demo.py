"""The site's left-turn demo (samples/demo/left-turn) was chosen from the truth alone: with perfect tracks, over any
plausible measured span (B first measured 60-90 m from A, until 0.1 s before the impact; a generous 1 m track sigma),
every left_turn() check clears by at least 0.5 m. The core clip (samples/left-turn) is hit so early in B's turn that
perfect tracks fail the half-lane check: it stays in the test set, the demo never counts toward accuracy."""

import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

from left_turn_margins import margins  # noqa: E402

from crashlens.fault import error_model as em  # noqa: E402

METRES = ("left_m (left - 2 sig_lat - lane/2)", "starts_own_half_m (-lat0)", "crossed_m (reach - sigma)")


def _measured(truth: dict, start_m: float, sigma: float = 1.0) -> dict:
    s = copy.deepcopy(truth)
    ti = s["impact"]["t"]
    a, b = (v["track"] for v in s["vehicles"])
    t0 = next(p["t"] for p, q in zip(a, b) if math.hypot(p["x"] - q["x"], p["y"] - q["y"]) <= start_m)
    for v in s["vehicles"]:
        for p in v["track"]:
            p["kind"] = "measured" if t0 - 1e-9 <= p["t"] <= ti - 0.1 + 1e-9 else "assumed"
            p["sigma"] = sigma
    return s


def _worst(name: str) -> float:
    truth = json.loads((ROOT / "samples" / name / "truth.json").read_text())
    with em.use("clicked"):
        return min(min(margins(_measured(truth, d))[k] for k in METRES) for d in (60, 70, 80, 90))


def test_the_demo_clears_every_left_turn_check_by_half_a_metre_with_perfect_tracks():
    assert _worst("demo/left-turn") >= 0.5


def test_the_core_clip_fails_with_perfect_tracks_so_it_stays_a_test_case_not_a_demo():
    assert _worst("left-turn") < 0


def test_the_demo_is_never_part_of_the_test_set():
    clip_files = ("dashcam.mp4", "truth.json")
    top = [p.name for p in (ROOT / "samples").iterdir() if any((p / f).is_file() for f in clip_files)]
    assert "demo" not in top  # eval_samples.py and eval_fault_noise.py read samples/<name> (and expanded/) only
