"""The measured error model (KITTI-TEST, realistic calibration) and the rules engine's 2-sigma margin."""

from __future__ import annotations

import pytest

from crashlens.fault import engine
from crashlens.fault import error_model as em
from crashlens.fault.rules import load_rules
from crashlens.schemas import Fact


def test_model_comes_from_a_results_file_and_grows_with_distance():
    m = em.MODEL
    assert m["source"]["pairs"].startswith("backend/data/eval_real/kitti_test_")
    assert em.lat_sigma(30.0) > em.lat_sigma(5.0) > 0
    assert em.along_sigma(30.0) > em.along_sigma(5.0) > 0
    # Between the band centres the value is interpolated, beyond them it is held (no extrapolation to zero).
    assert em.lat_sigma(1.0) == pytest.approx(em.lat_sigma(5.0))
    assert em.lat_sigma(500.0) == pytest.approx(em.lat_sigma(50.0))
    # A change within one track has no calibration bias in it: smaller than the absolute error.
    assert 0 < em.lat_change_sigma(15.0, 3.0) < em.lat_sigma(15.0)
    assert em.ego_speed_sigma(10.0) == pytest.approx(10.0 * em.MODEL["ego_speed_rel_total"])
    assert em.ego_speed_sigma(0.0) == 0.0


def _fact(type_: str, value: dict, actor: str = "B") -> Fact:
    return Fact(id="F1", actor=actor, type=type_, t=1.0, value=value, confidence=0.9, source="video", evidence={},
                status="measured", alternative=None)  # fmt: skip


def test_a_numeric_condition_must_hold_by_two_sigma():
    rules = [r for r in load_rules() if r.id == "unsafe_lane_change"]
    near = _fact(
        "lane_change", {"gap_s": 1.2, "gap_s_sigma": 0.2, "direction": "left", "entry_margin_s": 2.0}
    )  # 1.2 + 2*0.2 = 1.6 >= 1.5
    clear = _fact(
        "lane_change", {"gap_s": 0.9, "gap_s_sigma": 0.2, "direction": "left", "entry_margin_s": 2.0}
    )  # 0.9 + 0.4 = 1.3 < 1.5
    legacy = _fact(
        "lane_change", {"gap_s": 1.2, "direction": "left", "entry_margin_s": 2.0}
    )  # no sigma: compared as before
    assert not engine.fire_rules([near], rules)
    assert engine.fire_rules([clear], rules)
    assert engine.fire_rules([legacy], rules)


def test_every_numeric_rule_field_is_in_the_re_test():
    numeric = {
        (c.fact, c.field) for r in load_rules() for c in engine.leaves(r.when) if c.op in ("lt", "lte", "gt", "gte")
    }
    assert numeric, "rules have numeric conditions"
    assert numeric <= set(engine.retested_fields())


def test_a_lane_model_band_needs_enough_measured_samples(monkeypatch):
    """The lane-relative error must be measured (AV2 vs HD map) on enough samples before facts may use it."""
    thin = {"bands": [{"range": "40+ m", "centre_m": 50.0, "n": 15, "sd": 0.27, "bias_rms": 0.1, "total": 0.29}]}
    monkeypatch.setattr(em, "LANE", thin)
    assert em.lane_sigma(20.0) is None
    enough = {"bands": [dict(thin["bands"][0], n=em.MIN_LANE_SAMPLES)]}
    monkeypatch.setattr(em, "LANE", enough)
    assert em.lane_sigma(20.0) == pytest.approx(0.29)


def test_margins_follow_the_cases_calibration_source(monkeypatch):
    """Owner: user clicks that snapped to paint use the clicked-calibration error model (AV2 ideal clicks + 3 px
    jitter); auto-placed corners and the low-confidence fallback use the KITTI-TEST realistic model."""
    clicked = dict(em.MODEL, bands=[dict(b, lat_total=0.5) for b in em.MODEL["bands"]])
    monkeypatch.setitem(em.MODELS, "clicked", clicked)
    with em.use("clicked"):
        assert em.lat_sigma(15.0) == pytest.approx(0.5)
    realistic = em.lat_sigma(15.0)
    for source in ("auto", "low_confidence", None, "something else"):
        with em.use(source):
            assert em.lat_sigma(15.0) == pytest.approx(realistic)


def test_the_calibration_source_comes_from_who_placed_the_corners_and_the_paint():
    from crashlens.pipeline import reconstruct as rc

    assert rc.calibration_source("user", 4) == "clicked"
    assert rc.calibration_source("user", 2) == "clicked"
    assert rc.calibration_source("user", 1) == "low_confidence"
    assert rc.calibration_source("auto", 4) == "auto"


def test_the_calibration_source_survives_the_saved_report():
    """The facts read the source from recon.json, which is written through ReconReport: it must not be dropped."""
    from crashlens.schemas import ReconReport

    assert "calibration_source" in ReconReport.model_fields
    assert ReconReport.model_fields["calibration_source"].default is None


def test_a_kept_click_counts_half_a_snapped_corner():
    """Owner: a corner the user kept by hand ("Keep my click") sits between snapped and failed: it counts half as much
    as a corner on the paint toward the two needed for the clicked-calibration margins and no paint penalty."""
    from crashlens.pipeline import reconstruct as rc

    assert rc.calibration_source("user", 1, n_kept=2) == "clicked"  # 1 + 2 x 0.5 = 2
    assert rc.calibration_source("user", 1, n_kept=1) == "low_confidence"  # 1.5
    assert rc.calibration_source("user", 0, n_kept=4) == "clicked"
    assert rc.calibration_source("user", 0, n_kept=3) == "low_confidence"
    assert rc.paint_penalty(1, n_kept=2) == 0.0
    assert rc.paint_penalty(1, n_kept=1) == pytest.approx(0.1)
    assert rc.paint_penalty(1) == pytest.approx(0.1)  # unchanged without kept corners
    assert rc.calibration_source("auto", 0, n_kept=4) == "auto"


def test_kept_marks_only_corners_that_did_not_snap():
    from crashlens.pipeline import reconstruct as rc

    corners = [{"snapped": True}, {"snapped": False}, {"snapped": False}, {"snapped": True}]
    assert rc.apply_kept(corners, [True, True, False, False]) == 1  # a snapped corner needs no keeping
    assert [c["kept"] for c in corners] == [False, True, False, False]
    assert rc.apply_kept([dict(c) for c in corners], None) == 0


def test_the_request_and_report_carry_kept_corners():
    from crashlens.schemas import CalibrationRequest, ReconReport

    req = CalibrationRequest(points=[(0, 0)] * 4, width_m=3.66, length_m=12.19, confirmed=[True, False, False, True])
    assert req.confirmed == [True, False, False, True]
    assert CalibrationRequest(points=[(0, 0)] * 4, width_m=3.66, length_m=12.19).confirmed is None
    assert ReconReport.model_fields["corners_kept"].default == 0
