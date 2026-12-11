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
