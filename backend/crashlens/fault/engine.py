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


# ------------------------------------------------------------------ matching
def _find(facts: Sequence[Fact], ftype: str, actor: Actor) -> Fact | None:
    return next((f for f in facts if f.type == ftype and f.actor == actor), None)


def _test(cond: Condition, fact: Fact) -> bool:
    if cond.op == "exists":
        present = cond.field is None or cond.field in fact.value
        return present == bool(cond.operand)
    if cond.field is None or cond.field not in fact.value:
        return False
    try:
        return _CMP[cond.op](fact.value[cond.field], cond.operand)
    except TypeError:
        return False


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
        ordered = [r for r in rules if not r.unless_primary_fired] + [
            r for r in rules if r.unless_primary_fired
        ]
        for rule in ordered:
            if rule.unless_primary_fired and fired_primary:
                continue
            m = _match(rule.when, facts, d)
            if m is None:
                continue
            ctx = _context(m.facts, d)
            weight = rule.weight if rule.weight is not None else WEIGHT_FORMULAS[rule.weight_formula or ""](ctx)
            conf = min((f.confidence for f in m.confidence_facts), default=1.0)
            fired_primary = fired_primary or rule.primary
            hits.append(Hit(rule, d, weight, conf, m.facts, _explain(rule, ctx)))
    return hits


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
            fact_ids=[f.id for f in h.facts],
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
    split = Split(A=nominal, B=1 - nominal)
    return FaultResult(
        "ok",
        split,
        SplitRange(A=(lo, hi), B=(1 - hi, 1 - lo)),
        scores,
        fired,
        recovery_for(user_vehicle, split),
    )
