"""Fault engine: pure functions from (facts, rules) to a scored split. No I/O."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from ..schemas import Actor, Fact, FiredRule, Recovery, Split, SplitRange
from .rules import Condition, Group, Node, Rule

BAND = 0.1
RECOVERY_STATUTE = "Tex. Civ. Prac. & Rem. Code § 33.001"
RECOVERY_URL = "https://statutes.capitol.texas.gov/Docs/CP/htm/CP.33.htm#33.001"

# Named weight formulas (referenced from rules.yaml; YAML is never evaluated as code).
WEIGHT_FORMULAS: dict[str, Callable[[dict[str, Any]], float]] = {
    "unsafe_speed": lambda v: min(0.40, 0.10 + 0.05 * (float(v["over_mph"]) - 5)),
}

_CMP: dict[str, Callable[[Any, Any], bool]] = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "lt": lambda a, b: a < b,
    "lte": lambda a, b: a <= b,
    "gt": lambda a, b: a > b,
    "gte": lambda a, b: a >= b,
}


def other_of(d: Actor) -> Actor:
    return "B" if d == "A" else "A"


@dataclass(frozen=True)
class _Match:
    """Result of a passing condition tree: facts used and the ones that carry confidence."""

    facts: tuple[Fact, ...]
    confidence_facts: tuple[Fact, ...]


@dataclass(frozen=True)
class Hit:
    rule: Rule
    driver: Actor
    weight: float
    confidence: float
    facts: tuple[Fact, ...]
    explanation: str
    basis: str = "video"  # "evidence": rests on a fact from outside the video (police report, photo, witness)
    inferred: tuple[Fact, ...] = ()  # the facts carrying its confidence (an inferred light is marked in evidence)

    @property
    def confidence_facts_inferred(self) -> bool:
        return bool(self.inferred) and all(f.evidence.get("inferred") for f in self.inferred)

    def contribution(self, shift: float = 0.0) -> float:
        c = min(1.0, max(0.0, self.confidence + shift))
        return self.weight * c * self.rule.causation


@dataclass(frozen=True)
class FaultResult:
    status: str
    split: Split | None
    split_range: SplitRange | None
    scores: Split
    fired_rules: list[FiredRule]
    recovery: Recovery | None
    confidence: str = "normal"  # "low": weak primary evidence, or the outcome hinges on a fact within its own error
    confidence_reasons: tuple[str, ...] = ()


# ------------------------------------------------------------------ matching
def _find(facts: Sequence[Fact], ftype: str, actor: Actor) -> Fact | None:
    return next((f for f in facts if f.type == ftype and f.actor == actor), None)


MARGIN_SIGMA = 2.0  # a numeric condition must still hold with the value moved this many sigma against it
_USE_MARGIN = [True]  # switched off while the +-1/2 sigma re-test perturbs the raw values itself


def _test(cond: Condition, fact: Fact) -> bool:
    """A condition on one fact. A numeric comparison on a field that carries `<field>_sigma` (its measured 1-sigma
    uncertainty, crashlens/fault/error_model.py) only holds if it still holds MARGIN_SIGMA sigma against it."""
    if cond.op == "exists":
        present = cond.field is None or cond.field in fact.value
        return present == bool(cond.operand)
    if cond.field is None or cond.field not in fact.value:
        return False
    v = fact.value[cond.field]
    sig = fact.value.get(f"{cond.field}_sigma")
    if _USE_MARGIN[0] and cond.op in ("gt", "gte", "lt", "lte") and isinstance(v, (int, float)) and sig:
        v = v - MARGIN_SIGMA * sig if cond.op in ("gt", "gte") else v + MARGIN_SIGMA * sig
    try:
        return _CMP[cond.op](v, cond.operand)
    except TypeError:
        return False


def leaves(node: Node) -> list[Condition]:
    return [node] if isinstance(node, Condition) else [c for ch in node.children for c in leaves(ch)]


def retested_fields() -> dict[tuple[str, str], str]:
    """(fact, field) -> its sigma field, for every numeric field a rule compares: the +-1/2 sigma re-test covers all."""
    from .rules import load_rules

    out = dict(SIGMA_FIELDS_LEGACY)
    for r in load_rules():
        for c in leaves(r.when):
            if c.op in ("gt", "gte", "lt", "lte") and c.field:
                out.setdefault((c.fact, c.field), f"{c.field}_sigma")
    return out


def _match(node: Node, facts: Sequence[Fact], d: Actor) -> _Match | None:
    if isinstance(node, Group):
        results = [_match(c, facts, d) for c in node.children]
        if node.kind == "all":
            if any(r is None for r in results):
                return None
            hits = [r for r in results if r is not None]
            return _Match(
                tuple(f for r in hits for f in r.facts),
                tuple(f for r in hits for f in r.confidence_facts),
            )
        passing = [r for r in results if r is not None]
        if not passing:
            return None
        # `any`: rely on the best-supported passing branch.
        return max(passing, key=lambda r: min((f.confidence for f in r.confidence_facts), default=1.0))

    fact = _find(facts, node.fact, d if node.actor == "self" else other_of(d))
    if fact is None:
        return _Match((), ()) if node.optional else None
    if not _test(node, fact):
        return None
    counts = not node.optional or fact.status != "measured"
    return _Match((fact,), (fact,) if counts else ())


def _context(facts: Sequence[Fact], d: Actor) -> dict[str, Any]:
    ctx: dict[str, Any] = {"driver": d, "other": other_of(d)}
    for f in facts:
        for k, v in f.value.items():
            ctx.setdefault(k, v)
    return ctx


def _explain(rule: Rule, ctx: dict[str, Any]) -> str:
    try:
        return rule.explain.format_map(ctx)
    except (KeyError, ValueError, IndexError, TypeError):
        return f"{ctx['driver']}: {rule.title}."


def fire_rules(facts: Sequence[Fact], rules: Sequence[Rule]) -> list[Hit]:
    hits: list[Hit] = []
    for d in ("A", "B"):
        fired_primary = False
        ordered = [r for r in rules if not r.unless_primary_fired] + [r for r in rules if r.unless_primary_fired]
        for rule in ordered:
            if rule.unless_primary_fired and fired_primary:
                continue
            m = _match(rule.when, facts, d)
            if m is None:
                hit = _finding_hit(rule, facts, d)
                if hit is not None:
                    fired_primary = fired_primary or rule.primary
                    hits.append(hit)
                continue
            ctx = _context(m.facts, d)
            weight = rule.weight if rule.weight is not None else WEIGHT_FORMULAS[rule.weight_formula or ""](ctx)
            conf = min((f.confidence for f in m.confidence_facts), default=1.0)
            fired_primary = fired_primary or rule.primary
            basis = "evidence" if any(f.source not in VIDEO_SOURCES for f in m.confidence_facts or m.facts) else "video"
            hits.append(Hit(rule, d, weight, conf, m.facts, _explain(rule, ctx), basis, m.confidence_facts))
    return hits


# ------------------------------------------------------------------ outside evidence (police report, photo, witness)
VIDEO_SOURCES = ("video", "dispute", "user_claim")
EVIDENCE_LABEL = {
    "police_report": "based on police report, not measured from video",
    "photo": "based on photo, not measured from video",
    "witness": "based on witness statement, not measured from video",
}
CITATION_NOTE = "a citation is not a civil fault finding"
# Facts the video produces only when the event happened: absent while the vehicle was tracked means it didn't happen
# (a negative measurement), so outside evidence claiming it is a conflict, not a gap to fill.
NEGATIVE_WHEN_ABSENT = {
    "turning_left",
    "oncoming_ttc_s",
    "lane_change",
    "following_time_gap",
    "braking_onset",
    "impact",
}


def _video_facts(facts: Sequence[Fact]) -> list[Fact]:
    return [f for f in facts if f.type != "finding"]


def judge(node: Node, facts: Sequence[Fact], d: Actor) -> str:
    """What the facts (findings excluded) say about a rule's conditions for driver d: "pass", "false", or "unknown"
    (a fact the video can't measure is missing). An absent event fact of a tracked vehicle counts as false."""
    if isinstance(node, Group):
        parts = [judge(c, facts, d) for c in node.children]
        if node.kind == "all":
            return "false" if "false" in parts else "unknown" if "unknown" in parts else "pass"
        return "pass" if "pass" in parts else "unknown" if "unknown" in parts else "false"
    actor = d if node.actor == "self" else other_of(d)
    vf = _video_facts(facts)
    f = _find(vf, node.fact, actor)
    if f is None:
        if node.optional:
            return "pass"
        tracked = any(g.actor == actor and g.source == "video" for g in vf)
        return "false" if node.fact in NEGATIVE_WHEN_ABSENT and tracked else "unknown"
    return "pass" if _test(node, f) else "false"


def _evidence_weight(rule: Rule) -> float:
    if rule.weight is not None:
        return rule.weight
    return WEIGHT_FORMULAS[rule.weight_formula or ""]({"over_mph": 5.0})  # the rule's least weight: no measured amount


def _finding_hit(rule: Rule, facts: Sequence[Fact], d: Actor) -> Hit | None:
    """A rule fired by outside evidence (an officer's contributing factor, a citation, a witness): only when the video
    can't judge it (a missing fact it doesn't measure). Where the video judged it false, the evidence is a conflict."""
    found = [f for f in facts if f.type == "finding" and f.actor == d and f.value.get("rule_id") == rule.id]
    if not found or judge(rule.when, facts, d) != "unknown":
        return None
    best = max(found, key=lambda f: f.confidence)
    note = EVIDENCE_LABEL.get(best.source, "based on outside evidence, not measured from video")
    if best.value.get("kind") == "citation":
        note += f"; {CITATION_NOTE}"
    expl = f"{d}: {rule.title.lower()}: {best.value.get('detail', '')} ({note})."
    return Hit(rule, d, _evidence_weight(rule), best.confidence, tuple(found), expl, "evidence")


def basis_note(h: Hit) -> str | None:
    if h.basis == "video":
        return None
    notes = []
    for f in h.facts:
        if f.source in VIDEO_SOURCES:
            continue
        n = EVIDENCE_LABEL.get(f.source, "based on outside evidence, not measured from video")
        if f.value.get("kind") == "citation":
            n += f"; {CITATION_NOTE}"
        ref = f.evidence.get("evidence_id")
        notes.append(f"{f.type} {n}" + (f" (evidence {ref})" if ref else ""))
    return "; ".join(dict.fromkeys(notes)) or None


# ------------------------------------------------------------------ "why no rule fired" (Section 4.1)
# Which stage produces each fact, and when: a missing fact is traced back to it.
FACT_SOURCE = {
    "signal_state_at_entry": "only at a signalised intersection, when the light facing the driver was readable as they "
    "crossed the stop line (signal detection + reconstruction)",
    "stopped_at_stop_sign": "only at a stop-sign intersection (reconstruction of the approach)",
    "turning_left": "when the driver's heading turned left across the opposing half (reconstruction)",
    "oncoming_ttc_s": "with a left turn, from the other vehicle's distance and speed (reconstruction)",
    "following_time_gap": "when one vehicle followed the other in the same lane before a rear-end impact "
    "(reconstruction)",
    "could_avoid": "when the other vehicle was visible early enough to compute stopping distance (reconstruction)",
    "lane_change": "when a vehicle moved across a lane line before impact (reconstruction)",
    "speed_over_limit": "only when a posted limit is known (entered by the user or read from the dashcam overlay)",
    "left_of_center": "only when the user marked the left line of their lane as the center line (calibration)",
    "impact": "from the impact time and both footprints (reconstruction)",
    "braking_onset": "from the deceleration before impact (reconstruction)",
}


def _cond_text(c: Condition) -> str:
    who = "the other driver's" if c.actor == "other" else "the driver's"
    return f"{who} {c.fact}" + (f".{c.field}" if c.field else "") + f" {c.op} {c.operand}"


def _explain_node(node: Node, facts: Sequence[Fact], d: Actor) -> tuple[bool, list[str]]:
    """(passes, reasons) for a condition tree, with the measured values that decided it."""
    if isinstance(node, Group):
        parts = [_explain_node(c, facts, d) for c in node.children]
        ok = all(p for p, _ in parts) if node.kind == "all" else any(p for p, _ in parts)
        reasons = [r for p, rs in parts for r in rs if (not p) or ok]
        if node.kind == "any" and not ok:
            reasons = ["none of the alternatives held:"] + [r for _, rs in parts for r in rs]
        return ok, reasons
    actor = d if node.actor == "self" else other_of(d)
    f = _find(facts, node.fact, actor)
    if f is None:
        if node.optional:
            return True, [f"optional {node.fact} for {actor}: not extracted (no effect)"]
        return False, [
            f"missing: {node.fact} for {actor} was not extracted; it is produced "
            f"{FACT_SOURCE.get(node.fact, 'by the reconstruction')}"
        ]
    ok = _test(node, f)
    if node.field is None:
        val = "present"
    else:
        val = f.value.get(node.field, "absent")
    status = f" [{f.status}]" if f.status != "measured" else ""
    if ok:
        return True, [
            f"held: {node.fact}.{node.field or ''} = {val} ({node.op} {node.operand}), confidence "
            f"{f.confidence:.2f}{status}"
        ]
    return False, [
        f"false: {node.fact}.{node.field} = {val} for {actor} (needs {node.op} {node.operand}), "
        f"confidence {f.confidence:.2f}{status}"
    ]


def diagnose(facts: Sequence[Fact], rules: Sequence[Rule]) -> list[dict[str, Any]]:
    """For every rule and driver: did it fire, and exactly why or why not (missing fact and the stage that would
    produce it, or the condition that was false with its measured value)."""
    hits = {(h.rule.id, h.driver): h for h in fire_rules(facts, rules)}
    primary_fired = {h.driver for h in hits.values() if h.rule.primary}
    out = []
    for d in ("A", "B"):
        for rule in rules:
            h = hits.get((rule.id, d))
            if h is not None:
                ok, reasons = _explain_node(rule.when, facts, d)
                out.append(
                    {
                        "rule_id": rule.id,
                        "title": rule.title,
                        "driver": d,
                        "fired": True,
                        "confidence": round(h.confidence, 3),
                        "contribution": round(h.contribution(), 3),
                        "reasons": list(dict.fromkeys(reasons)),
                    }
                )
                continue
            if rule.unless_primary_fired and d in primary_fired:
                out.append(
                    {
                        "rule_id": rule.id,
                        "title": rule.title,
                        "driver": d,
                        "fired": False,
                        "reasons": ["skipped: a primary rule already fired for this driver"],
                    }
                )
                continue
            _, reasons = _explain_node(rule.when, facts, d)
            out.append(
                {
                    "rule_id": rule.id,
                    "title": rule.title,
                    "driver": d,
                    "fired": False,
                    "reasons": list(dict.fromkeys([r for r in reasons if not r.startswith("held:")] or reasons)),
                }
            )
    return out


# ------------------------------------------------------------------ scoring
def _scores(hits: Sequence[Hit], shift_a: float = 0.0, shift_b: float = 0.0) -> tuple[float, float]:
    sa = sum(h.contribution(shift_a) for h in hits if h.driver == "A")
    sb = sum(h.contribution(shift_b) for h in hits if h.driver == "B")
    return sa, sb


def _fault_a(sa: float, sb: float) -> float | None:
    total = sa + sb
    return None if total == 0 else sa / total


def recovery_for(user: Actor, split: Split) -> Recovery:
    fault_pct = round(100 * getattr(split, user))
    barred = fault_pct > 50
    recoverable = 0 if barred else 100 - fault_pct
    if barred:
        text = (
            f"At {fault_pct}% responsibility, you would recover nothing. "
            "Texas bars recovery above 50%, which is why this number matters."
        )
    else:
        text = (
            f"At {fault_pct}% responsibility, you could recover about {recoverable}% of your damages. "
            "At over 50%, you would recover nothing, which is why this number matters."
        )
    return Recovery(
        user_vehicle=user,
        fault_pct=fault_pct,
        barred=barred,
        recoverable_pct=recoverable,
        explanation=text,
        statute=RECOVERY_STATUTE,
        statute_url=RECOVERY_URL,
    )


# Minimum primary-rule evidence for a confident split, from the synthetic eval: correct verdicts there carry 0.40 to
# 0.72 (weakest: follow_too_close at +-3 px clicks); the bridge clip's single left_of_center carries 0.195.
MIN_PRIMARY_EVIDENCE = 0.30
# Facts whose deciding value has a measurement error: (value field, sigma field). The split is re-scored with the
# value at +-1 and +-2 sigma.
SIGMA_FIELDS_LEGACY = {("left_of_center", "over_at_impact_m"): "lateral_sigma_m"}  # facts from before <field>_sigma


def evaluate(facts: Sequence[Fact], rules: Sequence[Rule], user_vehicle: Actor) -> FaultResult:
    hits = fire_rules(facts, rules)
    sa, sb = _scores(hits)
    fired = [
        FiredRule(
            rule_id=h.rule.id,
            title=h.rule.title,
            statute=h.rule.statute,
            statute_url=h.rule.statute_url,
            charges=h.driver,
            primary=h.rule.primary,
            weight=h.weight,
            confidence=h.confidence,
            causation=h.rule.causation,
            contribution=h.contribution(),
            explanation=h.explanation,
            fact_ids=list(dict.fromkeys(f.id for f in h.facts)),  # each fact once, even if two conditions test it
            basis=h.basis,
            basis_note=basis_note(h),
        )
        for h in hits
    ]
    scores = Split(A=sa, B=sb)
    nominal = _fault_a(sa, sb)
    # A split needs at least one primary violation (red light, failure to yield, following too closely...).
    # Secondary rules (mild speeding, failing to avoid) adjust a split but never create one on their own: with
    # only those, the evidence doesn't show who caused the crash.
    if nominal is None or not any(h.rule.primary for h in hits):
        return FaultResult("insufficient_evidence", None, None, scores, fired, None)

    # Uncertainty: each side's confidences pushed against it, then the reverse.
    runs = [nominal]
    for shift_a, shift_b in ((-BAND, BAND), (BAND, -BAND)):
        fa = _fault_a(*_scores(hits, shift_a, shift_b))
        runs.append(nominal if fa is None else fa)
    lo, hi = min(runs), max(runs)
    # Confidence (T-03). Weak primary evidence, or a deciding fact that stops holding within its own measurement
    # error, can't support a hard split: the range widens and the verdict is labelled low confidence.
    reasons: list[str] = []
    primary = sum(h.contribution() for h in hits if h.rule.primary)
    if primary < MIN_PRIMARY_EVIDENCE:
        reasons.append(
            f"the evidence for a primary violation is weak ({primary:.2f}; a confident split needs "
            f"{MIN_PRIMARY_EVIDENCE:.2f})"
        )
    fields = retested_fields()
    todo = [
        (f, fld, f.value.get(f"{fld}_sigma") or f.value.get(sfld))
        for f in facts
        for (ft, fld), sfld in fields.items()
        if f.type == ft and isinstance(f.value.get(fld), (int, float))
    ]
    for f, fld, sig in todo:
        if not sig:
            continue
        sig = float(sig)
        failed = None
        for k in (-1, 1, -2, 2):
            mod = [
                g.model_copy(update={"value": {**g.value, fld: g.value[fld] + k * sig}}) if g.id == f.id else g
                for g in facts
            ]
            _USE_MARGIN[0] = False  # the re-test asks: does the raw comparison survive the value being k sigma off?
            try:
                h2 = fire_rules(mod, rules)
            finally:
                _USE_MARGIN[0] = True
            fa = _fault_a(*_scores(h2)) if any(h.rule.primary for h in h2) else None
            if fa is None:  # with this fact k sigma off, nothing is determined
                lo, hi = min(lo, 0.5), max(hi, 0.5)
                failed = failed or k
            else:
                lo, hi = min(lo, fa), max(hi, fa)
        if failed is not None:
            reasons.append(
                f"{f.type} for {f.actor}: {fld} = {f.value[fld]:.2f} with sigma {sig:.2f}; at {failed:+d} sigma "
                "no primary rule holds"
            )
    # Outside evidence alone (police report, photo, witness) never makes a confident split: if every primary rule that
    # fired rests on it, the range spans 50% and the verdict is low confidence.
    prim = [h for h in hits if h.rule.primary]
    if prim and all(h.basis == "evidence" for h in prim):
        reasons.append(
            "every primary violation rests on outside evidence (police report, photo or witness), not on "
            "a measurement from the video"
        )
        lo, hi = min(lo, 0.5), max(hi, 0.5)
    # A light state inferred from the other approach's light (not read from the video) is never enough on its own:
    # lights on different approaches don't always change together (an all-red interval, a protected left-arrow
    # phase), whether the other driver is oncoming or crossing. If it is the only primary violation charging a
    # driver, the range spans 50% and the verdict is low confidence.
    for d in ("A", "B"):
        mine = [h for h in prim if h.driver == d]
        if mine and all(h.confidence_facts_inferred for h in mine):
            reasons.append(
                f"the only violation charged to {d} rests on a light state inferred from {other_of(d)}'s light, not "
                "read from the video; a light worked out from another approach can be wrong (for example during an "
                "all-red interval or a protected left-arrow phase)"
            )
            lo, hi = min(lo, 0.5), max(hi, 0.5)
    split = Split(A=nominal, B=1 - nominal)
    return FaultResult(
        "ok",
        split,
        SplitRange(A=(lo, hi), B=(1 - hi, 1 - lo)),
        scores,
        fired,
        recovery_for(user_vehicle, split),
        "low" if reasons else "normal",
        tuple(reasons),
    )
