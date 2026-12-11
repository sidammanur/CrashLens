"""Regression tests for code/security review findings on Slice 1."""

import json
import threading

import pytest
from fastapi.testclient import TestClient

from crashlens import disputes, store
from crashlens.api import app
from crashlens.fault.engine import evaluate
from crashlens.fault.rules import load_rules
from crashlens.schemas import Fact

client = TestClient(app)
DEMO = "demo-left-turn"
URL = f"/cases/{DEMO}/disputes"


def post(fact_id, new_value, evidence="user_word"):
    return client.post(URL, json={"fact_id": fact_id, "new_value": new_value, "evidence_type": evidence})


def test_noop_dispute_rejected_and_does_not_raise_confidence():
    r = post("F4", {"signal_state": "green"}, "second_video")
    assert r.status_code == 422
    assert "same as the current value" in r.json()["detail"]
    assert client.get(f"/cases/{DEMO}/verdict").json()["disputes"] == []


def test_noop_is_checked_against_the_effective_value_after_a_flip():
    assert post("F4", {"signal_state": "green_arrow"}, "second_video").json()["dispute"]["outcome"] == "flipped"
    # green_arrow is now the effective value: re-asserting it is a no-op ...
    assert post("F4", {"signal_state": "green_arrow"}, "second_video").status_code == 422
    # ... while going back to the original value is a real change.
    assert post("F4", {"signal_state": "green"}, "user_word").status_code == 200


@pytest.mark.parametrize("bad", [{"nested": 1}, [1, 2], None])
def test_non_scalar_values_rejected(bad):
    assert post("F1", {"over_mph": bad}).status_code == 422


def test_non_finite_numbers_rejected():
    # Python's JSON parser accepts NaN/Infinity tokens; the validator must not.
    for token in ("NaN", "Infinity", "-Infinity"):
        body = '{"fact_id":"F1","new_value":{"over_mph":%s},"evidence_type":"user_word"}' % token
        r = client.post(URL, content=body, headers={"content-type": "application/json"})
        assert r.status_code == 422, token


def test_nested_original_field_cannot_be_disputed():
    # F7.contact is a dict in the original fact: not editable at all.
    assert post("F7", {"contact": {"A": "rear"}}).status_code == 422


def test_long_strings_rejected():
    assert post("F3", {"other": "B" * (disputes.MAX_STR_LEN + 1)}).status_code == 422


def test_active_dispute_cap(monkeypatch):
    monkeypatch.setattr("crashlens.verdicts.MAX_ACTIVE_DISPUTES", 2)
    assert post("F1", {"over_mph": 7.0}).status_code == 200
    assert post("F1", {"over_mph": 8.0}).status_code == 200
    assert post("F1", {"over_mph": 9.0}).status_code == 409
    assert client.delete(URL).status_code == 200
    assert post("F1", {"over_mph": 9.0}).status_code == 200


def test_concurrent_submits_log_a_consistent_chain():
    barrier = threading.Barrier(4)

    def go(i):
        barrier.wait()
        post("F1", {"over_mph": 10.0 + i})

    threads = [threading.Thread(target=go, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    logged = client.get(f"/cases/{DEMO}/verdict").json()["disputes"]
    assert len(logged) == 4
    # Each dispute's "before" split must equal the previous dispute's "after" split.
    for prev, cur in zip(logged, logged[1:]):
        assert cur["old_split"] == pytest.approx(prev["new_split"])


def test_explain_falls_back_on_type_error():
    rules = load_rules()
    facts = [
        Fact(id="X1", actor="B", type="turning_left", t=1, value={"heading_change_deg": 80}, confidence=0.9),
        Fact(id="X2", actor="B", type="oncoming_ttc_s", t=1, value={"ttc_s": 2.0, "other": "A"}, confidence=0.9),
    ]
    assert evaluate(facts, rules, "A").fired_rules  # sanity: left_turn_yield fires
    # A None reaching a "{ttc_s:.1f}" slot must fall back to plain text, not raise.
    from crashlens.fault import engine

    rule = next(r for r in rules if r.id == "left_turn_yield")
    text = engine._explain(rule, {"driver": "B", "other": "A", "ttc_s": None})
    assert text.startswith("B:")


def test_list_cases_dedupes_with_data_overriding_fixture(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    d = tmp_path / "cases" / DEMO
    d.mkdir(parents=True)
    meta = json.loads((store.FIXTURES_DIR / DEMO / "case.json").read_text())
    (d / "case.json").write_text(json.dumps({**meta, "description": "override"}))
    listed = [c for c in store.list_cases() if c.case_id == DEMO]
    assert len(listed) == 1 and listed[0].description == "override"


def test_missing_stage_file_is_404_not_500(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    d = tmp_path / "cases" / "half-done"
    d.mkdir(parents=True)
    meta = json.loads((store.FIXTURES_DIR / DEMO / "case.json").read_text())
    (d / "case.json").write_text(json.dumps({**meta, "case_id": "half-done"}))
    assert client.get("/cases/half-done").status_code == 200
    assert client.get("/cases/half-done/scene").status_code == 404
    assert client.get("/cases/half-done/verdict").status_code == 404
