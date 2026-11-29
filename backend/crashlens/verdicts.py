"""Orchestration: case files + disputes -> Verdict."""

from __future__ import annotations

import threading

from . import db, store
from .disputes import (
    EVIDENCE_CONFIDENCE,
    MAX_ACTIVE_DISPUTES,
    Dispute,
    DisputeInvalid,
    replay,
    validate,
)
from .fault.engine import diagnose, evaluate
from .fault.rules import load_rules
from .schemas import DisputeRecord, DisputeRequest, Fact, Verdict

_RULES = load_rules()
# Single-process MVP: one lock is enough to make dispute writes atomic.
_WRITE_LOCK = threading.Lock()


class FactNotFound(LookupError):
    pass


class TooManyDisputes(RuntimeError):
    pass


def _as_dispute(r: DisputeRecord) -> Dispute:
    return Dispute(r.fact_id, r.new_value, r.evidence_type)


def _build(case_id: str, records: list[DisputeRecord], extra: Dispute | None = None) -> Verdict:
    case = store.load_case(case_id)
    disputes = [_as_dispute(r) for r in records] + ([extra] if extra else [])
    facts, _ = replay(store.load_facts(case_id), disputes)
    res = evaluate(facts, _RULES, case.user_vehicle)
    return Verdict(
        case_id=case_id,
        evidence_sha256=case.evidence_sha256,
        status=res.status,  # type: ignore[arg-type]
        user_vehicle=case.user_vehicle,
        split=res.split,
        split_range=res.split_range,
        scores=res.scores,
        fired_rules=res.fired_rules,
        facts=facts,
        recovery=res.recovery,
        disputes=records,
        diagnostics=diagnose(facts, _RULES),
        confidence_level=res.confidence,  # type: ignore[arg-type]
        confidence_reasons=list(res.confidence_reasons),
    )


def get_verdict(case_id: str) -> Verdict:
    return _build(case_id, db.active_disputes(case_id))


def reset(case_id: str) -> Verdict:
    store.load_case(case_id)  # 404 for unknown cases
    with _WRITE_LOCK:
        db.void_disputes(case_id)
        return get_verdict(case_id)


def submit(case_id: str, req: DisputeRequest) -> tuple[DisputeRecord, Verdict]:
    """Raises CaseNotFound, FactNotFound, DisputeInvalid, TooManyDisputes."""
    store.load_case(case_id)
    originals = store.load_facts(case_id)
    fact = next((f for f in originals if f.id == req.fact_id), None)
    if fact is None:
        raise FactNotFound(req.fact_id)

    # Serialize read-compute-insert so concurrent POSTs can't log a stale old_split/outcome.
    with _WRITE_LOCK:
        before = get_verdict(case_id)
        if len(before.disputes) >= MAX_ACTIVE_DISPUTES:
            raise TooManyDisputes(case_id)
        effective = next(f for f in before.facts if f.id == fact.id)
        validate(fact, effective, req.new_value)
        return _record(case_id, req, fact, originals, before)


def _record(
    case_id: str, req: DisputeRequest, fact: Fact, originals: list[Fact], before: Verdict
) -> tuple[DisputeRecord, Verdict]:
    candidate = Dispute(req.fact_id, req.new_value, req.evidence_type)
    prior = [_as_dispute(r) for r in before.disputes]
    _, applied = replay(originals, [*prior, candidate])
    after = _build(case_id, before.disputes, candidate)
    record = db.insert_dispute(
        case_id,
        {
            "fact_id": fact.id,
            "actor": fact.actor,
            "old_value": applied[-1].old_value,
            "new_value": req.new_value,
            "evidence_type": req.evidence_type,
            "evidence_confidence": EVIDENCE_CONFIDENCE[req.evidence_type],
            "outcome": applied[-1].outcome,
            "old_split": before.split.A if before.split else None,
            "new_split": after.split.A if after.split else None,
            "note": req.note,
        },
        req.evidence_sha256,
    )
    return record, get_verdict(case_id)


__all__ = ["DisputeInvalid", "FactNotFound", "TooManyDisputes", "get_verdict", "reset", "submit"]
