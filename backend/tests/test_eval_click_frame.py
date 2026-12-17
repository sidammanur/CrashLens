"""The eval's simulated user calibrates on a frame where a dash start is near the car (the calibration screen's
instruction: lines as close to you as the road is visible). Frame 0 when it already has one within 3-10 m (the three
original samples, so their clicks and numbers are unchanged); otherwise the first such frame in the first second."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

import eval_samples as es  # noqa: E402


def _truth(name: str) -> dict:
    return json.loads((ROOT / "samples" / name / "truth.json").read_text())


@pytest.mark.parametrize("name", ["left-turn", "red-light", "rear-end"])
def test_the_original_samples_keep_frame_0(name):
    assert es.calibration_frame(_truth(name), 0.0, 30.0) == 0


def test_a_first_frame_with_only_a_far_dash_moves_to_a_frame_with_a_near_one():
    t = _truth("lane-change")
    assert es.dash_ahead_m(t, 0.0) > 10  # the first frame's nearest usable dash start is 12.4 m out
    k = es.calibration_frame(t, 0.0, 30.0)
    assert 0 < k <= 30
    assert 3.0 <= es.dash_ahead_m(t, k / 30.0) <= 10.0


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
