"""The noise harness runs each rendered scenario once, in the order of the published runs (the order fixes each
scenario's random draws). The calibration-frame experiment lives on branch exp/calib-frame (docs/exp-calib-frame.md)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))


def test_the_noise_harness_runs_each_rendered_scenario_once_including_lane_change():
    """Top-level samples (make eval's) plus the expanded set, minus expanded copies of a top-level sample (the
    lane-change sample is the expanded cut-in render, promoted)."""
    import eval_fault_noise as fn

    truths = [(ROOT / "samples" / n / "truth.json").read_text() for n in fn.SAMPLES]
    assert "lane-change" in fn.SAMPLES and "expanded/cut-in" not in fn.SAMPLES
    assert len(truths) == len(set(truths)) == 17  # 17 scenarios (stop-sign has no frame with B in view: 16 run)
    # the published order, the promoted scenario in its old place (same random draws for every other scenario)
    assert fn.SAMPLES[:3] == ("left-turn", "red-light", "rear-end")
    assert fn.SAMPLES[3:5] == ("expanded/centre-line-barely", "lane-change")
