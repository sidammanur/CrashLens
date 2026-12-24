import pytest

from crashlens import store
from crashlens.fault.engine import evaluate, recovery_for
from crashlens.fault.rules import load_rules
from crashlens.schemas import Fact, Split

RULES = load_rules()
DEMO = "demo-left-turn"


def fact(fid, actor, ftype, value, conf=0.9, t=1.0):
    return Fact(id=fid, actor=actor, type=ftype, t=t, value=value, confidence=conf)


def demo():
    return store.load_facts(DEMO)


def test_rules_load_with_statutes_and_urls():
    ids = [r.id for r in RULES]
    assert ids == [
        "red_light",
        "stop_sign",
        "left_turn_yield",
        "follow_too_close",
        "left_of_center",
        "unsafe_lane_change",
        "unsafe_speed",
        "failed_to_avoid",
    ]
    for r in RULES:
        assert r.statute and r.statute_url.startswith("https://statutes.capitol.texas.gov/")
        assert r.explain


def test_worked_example_91_9():
    res = evaluate(demo(), RULES, "A")
    assert res.status == "ok"
    assert res.split.B * 100 == pytest.approx(91, abs=0.5)
    assert res.split.B == pytest.approx(0.9097, abs=1e-4)
    by_id = {r.rule_id: r for r in res.fired_rules}
    assert set(by_id) == {"left_turn_yield", "unsafe_speed"}  # failed_to_avoid must not fire
    assert by_id["left_turn_yield"].charges == "B"
    assert by_id["left_turn_yield"].contribution == pytest.approx(0.68)
    assert by_id["unsafe_speed"].charges == "A"
    assert by_id["unsafe_speed"].contribution == pytest.approx(0.0675)
    assert "2.6 s away" in by_id["left_turn_yield"].explanation
    assert by_id["left_turn_yield"].fact_ids == ["F2", "F3", "F4"]


def test_failed_to_avoid_fires_without_primary_and_is_gated_by_primary():
    could = fact(
        "X1", "A", "could_avoid", {"could_avoid": True, "stop_distance_m": 30.0, "gap_m": 40.0, "margin_m": 10.0}
    )
    res = evaluate([could], RULES, "A")
    assert [r.rule_id for r in res.fired_rules] == ["failed_to_avoid"]
    assert res.fired_rules[0].contribution == pytest.approx(0.2 * 0.9 * 0.5)
    red = fact("X2", "A", "signal_state_at_entry", {"signal_state": "red"})
    res = evaluate([could, red], RULES, "A")
    assert [r.rule_id for r in res.fired_rules] == ["red_light"]


def test_insufficient_evidence_is_not_a_fake_5050():
    res = evaluate([fact("X", "A", "speed_over_limit", {"over_mph": 3, "limit_mph": 35, "speed_mph": 38})], RULES, "A")
    assert res.status == "insufficient_evidence"
    assert res.split is None and res.split_range is None and res.recovery is None


def test_range_brackets_nominal():
    res = evaluate(demo(), RULES, "A")
    lo, hi = res.split_range.A
    assert lo < res.split.A < hi
    blo, bhi = res.split_range.B
    assert blo == pytest.approx(1 - hi) and bhi == pytest.approx(1 - lo)
    assert blo < res.split.B < bhi


def test_single_sided_split_has_degenerate_range():
    res = evaluate([fact("X", "B", "signal_state_at_entry", {"signal_state": "red"})], RULES, "A")
    assert res.split.B == 1.0 and res.split_range.B == (1.0, 1.0)


def test_other_actor_condition_and_any_group():
    facts = [
        fact("I", "B", "impact", {"impact_type": "rear_end", "follower_certain": True}),
        fact("G", "B", "following_time_gap", {"gap_s": 1.2}),
    ]
    res = evaluate(facts, RULES, "A")
    assert [(r.rule_id, r.charges) for r in res.fired_rules] == [("follow_too_close", "B")]
    facts[1] = fact("G", "B", "following_time_gap", {"gap_s": 2.5})
    assert evaluate(facts, RULES, "A").status == "insufficient_evidence"


def test_green_arrow_exception_blocks_left_turn_yield():
    facts = demo()
    for f in facts:
        if f.id == "F4":
            f.value = {"signal_state": "green_arrow"}
    ids = [r.rule_id for r in evaluate(facts, RULES, "A").fired_rules]
    assert "left_turn_yield" not in ids


@pytest.mark.parametrize("over,weight", [(6, 0.15), (10, 0.35), (20, 0.40)])
def test_unsafe_speed_formula_capped(over, weight):
    res = evaluate([fact("S", "A", "speed_over_limit", {"over_mph": over, "limit_mph": 35})], RULES, "A")
    assert res.fired_rules[0].weight == pytest.approx(weight)


@pytest.mark.parametrize("a,barred,rec", [(0.51, True, 0), (0.50, False, 50), (0.09, False, 91)])
def test_recovery_bar(a, barred, rec):
    r = recovery_for("A", Split(A=a, B=1 - a))
    assert r.barred is barred and r.recoverable_pct == rec
    assert r.statute_url.endswith("CP.33.htm#33.001")


def test_recovery_text_matches_spec():
    r = recovery_for("A", Split(A=0.09, B=0.91))
    assert r.explanation.startswith("At 9% responsibility, you could recover about 91% of your damages.")


def test_every_explain_template_renders_cleanly():
    sample = {
        "ttc_s": 2.6,
        "gap_s": 1.0,
        "over_mph": 8.0,
        "limit_mph": 35.0,
        "stop_distance_m": 30.0,
        "gap_m": 20.0,
        "over_at_impact_m": 1.2,
    }
    from crashlens.fault.engine import _context

    f = fact("S", "A", "x", sample)
    ctx = _context([f], "A")
    for r in RULES:
        out = r.explain.format_map(ctx)
        assert "{" not in out


def test_optional_condition_counts_only_once_its_fact_is_disputed():
    """Accepted design: a present-but-undisputed optional fact adds no confidence to the rule."""
    base = [f for f in demo() if f.id in {"F2", "F3", "F4"}]
    measured = evaluate(base, RULES, "A")
    ltr = next(r for r in measured.fired_rules if r.rule_id == "left_turn_yield")
    assert ltr.confidence == pytest.approx(0.85)  # min(F2 .92, F3 .85); F4 .80 ignored
    assert "F4" in ltr.fact_ids
    contested = [f.model_copy(update={"status": "contested", "confidence": 0.56}) if f.id == "F4" else f for f in base]
    ltr2 = next(r for r in evaluate(contested, RULES, "A").fired_rules if r.rule_id == "left_turn_yield")
    assert ltr2.confidence == pytest.approx(0.56)


def test_secondary_rules_alone_never_produce_a_split():
    could = fact(
        "X", "A", "could_avoid", {"could_avoid": True, "stop_distance_m": 20.0, "gap_m": 30.0, "margin_m": 10.0}
    )
    res = evaluate([could], RULES, "A")
    assert res.status == "insufficient_evidence" and res.split is None
    assert [r.rule_id for r in res.fired_rules] == ["failed_to_avoid"]  # still shown, just not turned into a split


# ---------------------------------------------------------------- "why no rule fired" (Section 4.1)
def test_every_rule_and_driver_gets_a_specific_reason():
    from crashlens.fault.engine import diagnose

    only_impact = [
        fact("F1", "A", "impact", {"impact_type": "sideswipe", "contact": {}, "closing_speed_ms": 20.0}, conf=0.6)
    ]
    diag = diagnose(only_impact, RULES)
    assert len(diag) == 2 * len(RULES)
    by = {(d["rule_id"], d["driver"]): d for d in diag}
    ftc = by[("follow_too_close", "A")]
    assert not ftc["fired"]
    assert any("impact_type = sideswipe" in r and "eq rear_end" in r for r in ftc["reasons"])
    spd = by[("unsafe_speed", "B")]
    assert any("missing" in r and "speed_over_limit" in r and "posted limit" in r for r in spd["reasons"])
    loc = by[("left_of_center", "B")]
    assert any("left_of_center" in r and "center line" in r for r in loc["reasons"])


def test_fired_rules_are_marked_and_skips_are_explained():
    from crashlens.fault.engine import diagnose

    diag = {(d["rule_id"], d["driver"]): d for d in diagnose(demo(), RULES)}
    assert diag[("left_turn_yield", "B")]["fired"]  # the worked example: B turned left across A
    assert diag[("left_turn_yield", "B")]["contribution"] == pytest.approx(0.68)
    fta = diag[("failed_to_avoid", "B")]
    assert not fta["fired"] and any("primary rule already fired" in r for r in fta["reasons"])


# ---------------------------------------------------------------- edge cases (docs/edge-cases.md J-*)
def test_a_nan_or_out_of_range_confidence_is_rejected_at_the_boundary():
    from pydantic import ValidationError

    for bad in (float("nan"), -0.1, 1.5):
        with pytest.raises(ValidationError):
            fact("X", "A", "impact", {"impact_type": "rear_end"}, conf=bad)


def test_a_split_always_sums_to_100_percent():
    res = evaluate(demo(), RULES, "A")
    assert res.split.A + res.split.B == pytest.approx(1.0)
    assert res.split_range.A[0] <= res.split.A <= res.split_range.A[1]


# ---------------------------------------------------------------- T-03: one weak rule is not a 100/0 certainty
def test_one_weak_rule_never_gives_a_100_0_split_with_a_zero_width_range():
    loc = fact(
        "L",
        "B",
        "left_of_center",
        {
            "over_at_impact": True,
            "over_at_impact_m": 0.93,
            "lateral_sigma_m": 0.25,
            "max_over_m": 0.93,
            "over_duration_s": 0.2,
        },
        conf=0.23,
    )
    res = evaluate([loc], RULES, "A")
    assert res.status == "ok" and res.confidence == "low"
    assert res.split_range.B[0] < res.split_range.B[1]  # not a zero-width range
    assert res.split_range.B[0] <= 0.5  # at -2 sigma the rule no longer holds: no determination is plausible
    assert any("weak" in r for r in res.confidence_reasons) and any("sigma" in r for r in res.confidence_reasons)


def test_strong_evidence_keeps_a_normal_confidence_verdict():
    res = evaluate(demo(), RULES, "A")
    assert res.confidence == "normal" and not res.confidence_reasons


def test_diagnostics_list_each_reason_once():
    """Two conditions on one missing fact (left of centre) gave the same reason twice (duplicate React keys)."""
    from crashlens.fault.engine import diagnose

    for d in diagnose([], RULES):
        assert len(d["reasons"]) == len(set(d["reasons"])), (d["rule_id"], d["reasons"])


# ---------------------------------------------------------------- inferred light state (never firm on its own)
def _light(fid, actor, state, inferred):
    f = fact(fid, actor, "signal_state_at_entry", {"signal_state": state, "crossed_stop_line": True},
             conf=0.55 if inferred else 0.9)  # fmt: skip
    return f.model_copy(update={"evidence": {"inferred": True}}) if inferred else f


def test_an_inferred_light_alone_never_makes_a_firm_verdict():
    """Owner: oncoming traffic doesn't always share A's phase (protected left arrows), so a red worked out from A's
    light is not enough on its own: the verdict is low confidence and its range reaches 50 %."""
    res = evaluate([_light("F1", "A", "green", False), _light("F2", "B", "red", True)], RULES, "A")
    assert res.status == "ok" and res.split.B > 0.5  # the nominal split stands, labelled
    assert res.confidence == "low"
    assert any("inferred" in r for r in res.confidence_reasons), res.confidence_reasons
    # the wording holds for cross traffic as well as oncoming traffic (Sid, 2026-12-23): no "oncoming" in it
    reason = next(r for r in res.confidence_reasons if "inferred" in r)
    assert "oncoming" not in reason and "can be wrong" in reason, reason
    assert res.split_range.B[0] <= 0.5


def test_a_seen_light_or_a_second_measured_violation_stays_firm():
    seen = evaluate([_light("F1", "A", "green", False), _light("F2", "B", "red", False)], RULES, "A")
    assert seen.confidence == "normal"
    both = evaluate(
        [
            _light("F1", "A", "green", False),
            _light("F2", "B", "red", True),
            fact("F3", "B", "turning_left", {"direction": "left"}),
            fact("F4", "B", "oncoming_ttc_s", {"ttc_s": 1.0}),
        ],
        RULES,
        "A",
    )
    assert ("left_turn_yield", "B") in {(r.rule_id, r.charges) for r in both.fired_rules}
    assert not any("inferred" in r for r in both.confidence_reasons)


def test_the_extracted_inferred_light_is_marked():
    import json
    from pathlib import Path

    from crashlens.pipeline import facts as facts_stage
    from crashlens.schemas import CaseMeta

    path = Path(__file__).resolve().parents[2] / "samples" / "red-light" / "truth.json"
    if not path.is_file():
        pytest.skip("samples not generated")
    truth = json.loads(path.read_text())
    meta = CaseMeta(
        case_id="red-light",
        evidence_sha256="0" * 64,
        received_at="2026-11-21T00:00:00Z",
        location_type=truth["meta"]["location_type"],
        posted_limit_mph=truth["meta"]["posted_limit_mph"],
    )
    scene = {k: v for k, v in truth.items() if k != "meta"}
    facts = facts_stage.extract(scene, meta, {"confidence": 0.85, "signals_inferred": ["SB"]})
    light = {f.actor: f for f in facts if f.type == "signal_state_at_entry"}
    assert light["B"].evidence.get("inferred") is True
    assert not light["A"].evidence.get("inferred")
