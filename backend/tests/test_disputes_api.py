import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from crashlens import db
from crashlens.api import app

client = TestClient(app)
DEMO = "demo-left-turn"
GA = {"fact_id": "F4", "new_value": {"signal_state": "green_arrow"}}


def post(evidence, **extra):
    return client.post(f"/cases/{DEMO}/disputes", json={**GA, "evidence_type": evidence, **extra})


def fact(verdict, fid):
    return next(f for f in verdict["facts"] if f["id"] == fid)


def test_baseline_verdict():
    v = client.get(f"/cases/{DEMO}/verdict").json()
    assert v["status"] == "ok" and v["user_vehicle"] == "A"
    assert v["split"]["B"] == pytest.approx(0.9097, abs=1e-3)
    assert v["recovery"]["recoverable_pct"] == 91 and v["recovery"]["barred"] is False
    assert v["narrative"] is None and "not legal advice" in v["disclaimer"]
    assert v["disputes"] == []
    assert {r["rule_id"] for r in v["fired_rules"]} == {"left_turn_yield", "unsafe_speed"}


def test_dispute_ladder_user_word_photo_second_video():
    r1 = post("user_word", note="it was an arrow").json()
    assert r1["dispute"]["outcome"] == "contested"
    f4 = fact(r1["verdict"], "F4")
    assert f4["confidence"] == pytest.approx(0.56) and f4["status"] == "contested"
    assert f4["value"] == {"signal_state": "green"}
    assert f4["alternative"]["value"] == {"signal_state": "green_arrow"}
    assert r1["verdict"]["split"]["B"] * 100 == pytest.approx(87, abs=0.5)
    assert r1["dispute"]["old_split"] == pytest.approx(0.0903, abs=1e-3)
    assert r1["dispute"]["new_split"] == pytest.approx(r1["verdict"]["split"]["A"])

    r2 = post("photo").json()
    assert r2["dispute"]["outcome"] == "contested"
    assert fact(r2["verdict"], "F4")["confidence"] == pytest.approx(0.24)
    assert r2["verdict"]["split"]["B"] * 100 == pytest.approx(74, abs=0.5)

    r3 = post("second_video").json()
    assert r3["dispute"]["outcome"] == "flipped"
    f4 = fact(r3["verdict"], "F4")
    assert f4["status"] == "corrected" and f4["source"] == "dispute" and f4["confidence"] == 0.9
    assert f4["value"] == {"signal_state": "green_arrow"}
    assert f4["alternative"]["value"] == {"signal_state": "green"}
    # B's left-turn violation is gone; mild speeding alone doesn't show who caused the crash -> no split
    assert r3["verdict"]["status"] == "insufficient_evidence" and r3["verdict"]["split"] is None
    assert [r["rule_id"] for r in r3["verdict"]["fired_rules"]] == ["unsafe_speed"]
    assert len(r3["verdict"]["disputes"]) == 3
    assert r3["dispute"]["created_at"].endswith("Z")


def test_originals_never_overwritten():
    post("second_video")
    from crashlens import store

    assert store.load_facts(DEMO)[3].value == {"signal_state": "green"}


def test_reset_voids_not_deletes():
    post("user_word")
    v = client.delete(f"/cases/{DEMO}/disputes").json()
    assert v["disputes"] == [] and v["split"]["B"] == pytest.approx(0.9097, abs=1e-3)
    with sqlite3.connect(db.db_path()) as c:
        rows = c.execute("SELECT voided_at, old_value, new_value, outcome FROM disputes").fetchall()
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert len(rows) == 1 and rows[0][0] is not None
    assert json.loads(rows[0][2]) == {"signal_state": "green_arrow"} and rows[0][3] == "contested"
    assert {"disputes", "outcomes"} <= tables


def test_errors():
    assert post("telepathy").status_code == 422
    assert (
        client.post(f"/cases/{DEMO}/disputes", json={**GA, "evidence_type": "photo", "fact_id": "F99"}).status_code
        == 404
    )
    assert client.post("/cases/nope/disputes", json={**GA, "evidence_type": "photo"}).status_code == 404
    bad_key = {"fact_id": "F4", "new_value": {"colour": "red"}, "evidence_type": "photo"}
    assert client.post(f"/cases/{DEMO}/disputes", json=bad_key).status_code == 422
    bad_enum = {"fact_id": "F4", "new_value": {"signal_state": "purple"}, "evidence_type": "photo"}
    assert client.post(f"/cases/{DEMO}/disputes", json=bad_enum).status_code == 422
    bad_type = {"fact_id": "F1", "new_value": {"over_mph": "lots"}, "evidence_type": "photo"}
    assert client.post(f"/cases/{DEMO}/disputes", json=bad_type).status_code == 422
    empty = {"fact_id": "F4", "new_value": {}, "evidence_type": "photo"}
    assert client.post(f"/cases/{DEMO}/disputes", json=empty).status_code == 422
    assert client.get("/cases/nope/verdict").status_code == 404
    assert client.delete("/cases/nope/disputes").status_code == 404
    assert client.get(f"/cases/{DEMO}/verdict").json()["disputes"] == []  # failures stored nothing


def test_sql_injection_attempt_is_inert():
    r = post("user_word", note="'); DROP TABLE disputes; --")
    assert r.status_code == 200
    assert client.get(f"/cases/{DEMO}/verdict").json()["disputes"][0]["note"].startswith("');")


def test_equal_confidence_evidence_only_contests():
    """second_video (0.9) does not beat a 0.9-confidence measurement: it is contested, not flipped."""
    r = client.post(
        f"/cases/{DEMO}/disputes",
        json={"fact_id": "F1", "new_value": {"over_mph": 2.0}, "evidence_type": "second_video"},
    ).json()
    assert r["dispute"]["outcome"] == "contested"
    speed = next(x for x in r["verdict"]["fired_rules"] if x["rule_id"] == "unsafe_speed")
    assert speed["confidence"] == pytest.approx(0.09)
    assert r["verdict"]["split"]["B"] > 0.9097


def test_tests_never_use_backend_data(_tmp_data_dir):
    # The dev server may legitimately own backend/data/crashlens.db; tests must just never touch it.
    repo_db = Path(__file__).resolve().parents[1] / "data" / "crashlens.db"
    before = repo_db.stat().st_mtime_ns if repo_db.exists() else None
    post("user_word")
    assert db.db_path().parent == _tmp_data_dir and db.db_path().exists()
    after = repo_db.stat().st_mtime_ns if repo_db.exists() else None
    assert after == before
