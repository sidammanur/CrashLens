"""The landing hero's "what if" slider is precomputed by the real fault engine (scripts/hero_gap_sweep.py): the
left-turn sample's facts (the run with exact calibration clicks, which has the turning and gap facts), with only the
gap to the oncoming car changed, in 0.1 s steps plus the measured value. This test regenerates the file and fails if
it differs from the committed one, so the slider can't drift from the engine."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

import hero_gap_sweep as hs  # noqa: E402


def test_the_committed_sweep_matches_the_engine():
    assert hs.sweep() == json.loads(hs.OUT.read_text())


def test_it_opens_on_the_measured_case_and_the_rule_turns_on_and_off():
    s = hs.sweep()
    measured = [st for st in s["steps"] if st["measured"]]
    assert len(measured) == 1 and measured[0]["gap_s"] == s["measured_gap_s"]
    assert measured[0]["left_turn_rule"] == "applies"
    states = {st["left_turn_rule"] for st in s["steps"]}
    assert "applies" in states and len(states) > 1  # dragging changes whether § 545.152 applies
    gaps = [st["gap_s"] for st in s["steps"]]
    assert gaps == sorted(gaps)


def test_only_the_gap_changes():
    base = hs.load_facts()
    for g in (0.5, 3.0):
        changed = hs.with_gap(base, g)
        diffs = [(a["id"], k) for a, b in zip(base, changed) for k in a["value"] if a["value"][k] != b["value"][k]]
        assert diffs == [(hs.gap_fact(base)["id"], "ttc_s")]
