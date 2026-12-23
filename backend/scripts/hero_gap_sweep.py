"""The landing hero's "what if" slider, precomputed by the real fault engine.

Source: the left-turn sample reconstructed with exact calibration clicks (backend/fixtures/hero-left-turn; the run with
±1.5 px clicks produces no turning or gap facts). For each gap to the oncoming car from 0.5 s to 6.0 s in 0.1 s steps,
plus the measured gap, only the gap fact's value (oncoming_ttc_s.ttc_s) changes; its measured uncertainty stays. The
engine (crashlens.fault.engine.evaluate, as the app's verdict uses it) gives the verdict, range, confidence and whether
the left-turn rule (§ 545.152) applies. tests/test_hero_gap_sweep.py regenerates it and fails if it differs.

  .venv/bin/python scripts/hero_gap_sweep.py      writes frontend/public/landing/hero/gap-sweep.json
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from crashlens.fault.engine import MARGIN_SIGMA, evaluate  # noqa: E402
from crashlens.fault.rules import load_rules  # noqa: E402
from crashlens.schemas import Fact  # noqa: E402

FIXTURE = ROOT / "backend" / "fixtures" / "hero-left-turn"
OUT = ROOT / "frontend" / "public" / "landing" / "hero" / "gap-sweep.json"
RULE = "left_turn_yield"
GAPS = [round(0.5 + 0.1 * k, 1) for k in range(36)]  # 0.5 ... 4.0 s: just past where the verdict changes (3.5 s)


def load_facts() -> list[dict]:
    return json.loads((FIXTURE / "facts.json").read_text())


def gap_fact(facts: list[dict]) -> dict:
    return next(f for f in facts if f["type"] == "oncoming_ttc_s")


def with_gap(facts: list[dict], gap_s: float) -> list[dict]:
    out = copy.deepcopy(facts)
    gap_fact(out)["value"]["ttc_s"] = gap_s
    return out


def _plain(x):
    """Pydantic models (the engine's Split, ranges) as plain JSON values."""
    if hasattr(x, "model_dump"):
        return _plain(x.model_dump())
    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    return x


def _step(facts: list[dict], gap_s: float, measured: bool, user: str) -> dict:
    res = evaluate([Fact.model_validate(f) for f in facts], load_rules(), user)
    fired = [r for r in res.fired_rules if r.rule_id == RULE]
    return {
        "gap_s": gap_s, "measured": measured, "status": res.status, "split": _plain(res.split),
        "split_range": _plain(res.split_range), "confidence": res.confidence,
        "confidence_reasons": list(res.confidence_reasons),
        "left_turn_rule": "applies" if fired else "does not apply",
        "fired": sorted(r.rule_id for r in res.fired_rules),
    }


def gap_threshold() -> float:
    """The rule's own limit on the gap (rules.yaml: oncoming_ttc_s.ttc_s lt 4.0), so the hero can say why it stops."""
    rule = next(r for r in load_rules() if r.id == RULE)
    cond = next(c for c in rule.when.children if getattr(c, "fact", None) == "oncoming_ttc_s")
    assert cond.op == "lt" and cond.field == "ttc_s", cond
    return float(cond.operand)


def sweep() -> dict:
    facts = load_facts()
    user = json.loads((FIXTURE / "case.json").read_text())["user_vehicle"]
    g0 = gap_fact(facts)["value"]
    steps = [_step(with_gap(facts, g), g, False, user) for g in GAPS if abs(g - g0["ttc_s"]) > 1e-9]
    steps.append(_step(facts, g0["ttc_s"], True, user))
    steps.sort(key=lambda s: s["gap_s"])
    return {"source": "backend/fixtures/hero-left-turn (left-turn sample, exact calibration clicks)",
            "rule": RULE, "statute": "Tex. Transp. Code § 545.152", "measured_gap_s": g0["ttc_s"],
            "gap_sigma_s": g0.get("ttc_s_sigma"), "measured_distance_m": g0.get("distance_m"),
            "fact_t": gap_fact(facts).get("t"), "rule_threshold_s": gap_threshold(), "margin_sigma": MARGIN_SIGMA,
            "steps": steps}  # fmt: skip


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    data = sweep()
    OUT.write_text(json.dumps(data, indent=1) + "\n")
    on = [s["gap_s"] for s in data["steps"] if s["left_turn_rule"] == "applies"]
    print(f"{len(data['steps'])} steps; § 545.152 applies from {min(on)} to {max(on)} s; "
          f"measured {data['measured_gap_s']} s")
