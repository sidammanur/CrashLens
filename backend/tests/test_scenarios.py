"""The synthetic crash scenarios (scripts/scenarios.py) behind the fault-noise test."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

import eval_samples as es  # noqa: E402
import scenarios as sc  # noqa: E402

from crashlens.fault.rules import load_rules  # noqa: E402


def test_the_set_covers_every_primary_rule_with_borderline_and_near_miss_variants():
    made = {name: make() for name, make in sc.SCENARIOS.items()}
    assert len(made) >= 15
    charged = {es.STATUTE_RULE[st] for s in made.values() for st in es.STATUTE_RULE if st in s.expect}
    primary = {r.id for r in load_rules() if r.primary}
    assert primary <= charged, primary - charged
    variants = {s.variant for s in made.values()}
    assert {"core", "borderline", "near-miss"} <= variants
    assert {s.expect[0] for s in made.values()} == {"A", "B"}  # both the camera car and the other driver at fault


def test_committed_truth_files_match_the_generator():
    for d in sorted((ROOT / "samples" / "expanded").glob("*/")):
        truth = json.loads((d / "truth.json").read_text())
        assert truth["meta"]["expect"] == sc.SCENARIOS[d.name]().expect


def test_the_harness_taps_the_ground_truth_vehicles_box_centre():
    """A user's tap on the other vehicle: the projected centre of B's box on the requested frame."""
    truth = json.loads((ROOT / "samples" / "rear-end" / "truth.json").read_text())
    u, v = es.tap_other(truth, clip_start_s=0.0, fps=10, frame=20)
    assert abs(u - es.WIDTH / 2) < 60  # the car ahead in the same lane: near the image's centre column
    assert 0 < v < es.HEIGHT
    a, b = es.interp_pose(truth["vehicles"][0]["track"], 2.0), es.interp_pose(truth["vehicles"][1]["track"], 2.0)
    assert b["y"] > a["y"]  # it is ahead of the camera


def test_without_a_requested_frame_the_tap_goes_on_the_latest_frame_where_b_is_in_the_picture():
    truth = json.loads((ROOT / "samples" / "expanded" / "left-turn-camera-car" / "truth.json").read_text())
    fps, t_imp = 10, truth["impact"]["t"]
    k = es.visible_tap_frame(truth, 0.0, fps, int(t_imp * fps))
    assert k is not None and k < int(t_imp * fps)
    u, v = es.tap_other(truth, 0.0, fps, k)
    assert (
        es.TAP_MARGIN_PX <= u <= es.WIDTH - es.TAP_MARGIN_PX and es.TAP_MARGIN_PX <= v <= es.HEIGHT - es.TAP_MARGIN_PX
    )


def test_cross_traffic_at_a_stop_line_is_out_of_view_so_there_is_no_frame_to_tap():
    """Stop sign: the camera car waits at its line and B comes from the left along the cross street, 5-6 m ahead of
    the camera. With a 110-degree lens B is out of the picture until it is about 8 m to the side, i.e. until the
    last fraction of a second: no frame to tap, and the app's refusal stands (no result for this scenario)."""
    truth = json.loads((ROOT / "samples" / "expanded" / "stop-sign" / "truth.json").read_text())
    assert es.visible_tap_frame(truth, 0.0, 10, int(truth["impact"]["t"] * 10)) is None
