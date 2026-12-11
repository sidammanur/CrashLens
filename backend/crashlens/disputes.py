"""Dispute semantics: effective facts are always replayed from the ORIGINAL facts."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from .schemas import EvidenceType, Fact

EVIDENCE_CONFIDENCE: dict[str, float] = {
    "second_video": 0.9,
    "police_report": 0.75,  # an officer's findings (evidence/facts.py CONF_OFFICER)
    "photo": 0.7,
    "witness": 0.6,
    "user_word": 0.3,
}
SIGNAL_STATES = {"red", "yellow", "green", "green_arrow", "unknown"}


class DisputeInvalid(ValueError):
    pass


@dataclass(frozen=True)
class Dispute:
    fact_id: str
    new_value: dict
    evidence_type: EvidenceType


@dataclass(frozen=True)
class Applied:
    outcome: str  # "flipped" | "contested"
    old_value: dict


MAX_STR_LEN = 64
MAX_ACTIVE_DISPUTES = 50


def _kind(v: object) -> str:
    return "bool" if isinstance(v, bool) else "num" if isinstance(v, (int, float)) else type(v).__name__


EXCEPTION_CLAIM_MAX = 0.5  # a claimed statutory exception can at most halve a fact's confidence (see replay)


def _is_exception_claim(fact: Fact, new_value: dict) -> bool:
    return set(new_value) == {"exception"} and isinstance(fact.value.get("exceptions"), dict)


def validate(original: Fact, effective: Fact, new_value: dict) -> None:
    """Check a correction against the fact's original schema and its current (effective) value. A fact that lists
    statutory exceptions also accepts {"exception": <one of them>}: a claim that the exception applied."""
    if not new_value:
        raise DisputeInvalid("Change at least one value to dispute this fact.")
    if _is_exception_claim(original, new_value):
        if new_value["exception"] not in original.value["exceptions"]:
            raise DisputeInvalid(f"exception must be one of: {', '.join(original.value['exceptions'])}")
        return
    unknown = sorted(set(new_value) - set(original.value))
    if unknown:
        raise DisputeInvalid(f"unknown field(s) for {original.type}: {', '.join(unknown)}")
    for k, v in new_value.items():
        kind = _kind(original.value[k])
        if kind not in ("bool", "num", "str"):
            raise DisputeInvalid(f"field '{k}' cannot be disputed")
        if _kind(v) != kind:
            raise DisputeInvalid(f"field '{k}' must be a {kind}")
        if kind == "num" and not math.isfinite(v):
            raise DisputeInvalid(f"field '{k}' must be a finite number")
        if kind == "str" and len(v) > MAX_STR_LEN:
            raise DisputeInvalid(f"field '{k}' is longer than {MAX_STR_LEN} characters")
        if k == "signal_state" and v not in SIGNAL_STATES:
            raise DisputeInvalid(f"The light colour must be one of: {', '.join(sorted(SIGNAL_STATES))}.")
    if all(effective.value.get(k) == v for k, v in new_value.items()):
        raise DisputeInvalid("That is the same as the current value. Change it to dispute the fact.")


def replay(originals: Sequence[Fact], disputes: Sequence[Dispute]) -> tuple[list[Fact], list[Applied]]:
    """Apply disputes in order. Returns effective facts and one Applied per dispute."""
    state = {f.id: f.model_copy(deep=True) for f in originals}
    base_conf = {f.id: f.confidence for f in originals}  # confidence before any contest
    e_max: dict[str, float] = {}
    applied: list[Applied] = []
    for d in disputes:
        fact = state[d.fact_id]
        e = EVIDENCE_CONFIDENCE[d.evidence_type]
        old_value = dict(fact.value)
        if _is_exception_claim(fact, d.new_value):
            # A claimed exception (passing, an obstruction, ...) never replaces what was measured: it lowers the
            # confidence in proportion to the evidence, at most by EXCEPTION_CLAIM_MAX (§ 545.051(a)(2), for one,
            # still requires yielding to a vehicle that is an immediate hazard).
            name = d.new_value["exception"]
            fact.value = {
                **fact.value,
                "exceptions": {**fact.value["exceptions"], name: f"claimed ({d.evidence_type})"},
            }
            fact.confidence = fact.confidence * (1 - EXCEPTION_CLAIM_MAX * e)
            fact.status = "contested"
            applied.append(Applied("contested", old_value))
            continue
        if e > base_conf[d.fact_id]:
            fact.alternative = {"value": old_value, "confidence": fact.confidence}
            fact.value = {**fact.value, **d.new_value}
            fact.confidence = e
            fact.status = "corrected"
            fact.source = "dispute"
            base_conf[d.fact_id] = e
            e_max.pop(d.fact_id, None)
            applied.append(Applied("flipped", old_value))
        else:
            e_max[d.fact_id] = max(e_max.get(d.fact_id, 0.0), e)
            fact.confidence = base_conf[d.fact_id] * (1 - e_max[d.fact_id])
            fact.status = "contested"
            fact.alternative = {
                "value": {**fact.value, **d.new_value},
                "confidence": e,
                "evidence_type": d.evidence_type,
            }
            applied.append(Applied("contested", old_value))
    return list(state.values()), applied
