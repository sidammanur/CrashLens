from fastapi.testclient import TestClient

from crashlens import store
from crashlens.api import app

client = TestClient(app)
DEMO = "demo-left-turn"


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_sample_fixtures_validate_against_contracts():
    scene = store.load_scene(DEMO)
    facts = store.load_facts(DEMO)
    case = store.load_case(DEMO)
    assert scene.evidence_sha256 == case.evidence_sha256
    assert {v.id for v in scene.vehicles} == {"A", "B"}
    assert len(scene.vehicles[0].track) == scene.fps * scene.duration_s + 1
    assert len({f.id for f in facts}) == len(facts)


def test_list_cases_includes_demo():
    ids = [c["case_id"] for c in client.get("/cases").json()]
    assert DEMO in ids


def test_get_scene():
    r = client.get(f"/cases/{DEMO}/scene")
    assert r.status_code == 200
    assert r.json()["impact"]["type"] == "angle"


def test_unknown_case_404():
    assert client.get("/cases/nope/scene").status_code == 404


def test_case_id_traversal_rejected():
    assert client.get("/cases/..%2F..%2Fetc/scene").status_code == 404
