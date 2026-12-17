"""Every bundled sample case (backend/fixtures/) opens and yields a verdict through the API: the landing page and the
static demo link to them, so a broken fixture would be a dead link."""

import json

import pytest
from fastapi.testclient import TestClient

from crashlens import store
from crashlens.api import app

client = TestClient(app)
FIXTURES = sorted(p.name for p in store.FIXTURES_DIR.iterdir() if (p / "case.json").exists())


def test_the_three_samples_the_landing_links_to_are_bundled():
    assert {"demo-left-turn", "demo-red-light", "demo-rear-end"} <= set(FIXTURES)


@pytest.mark.parametrize("cid", FIXTURES)
def test_fixture_opens_with_scene_and_verdict(cid, monkeypatch):
    monkeypatch.setenv("CRASHLENS_INCLUDE_FIXTURES", "1")
    meta = client.get(f"/cases/{cid}")
    assert meta.status_code == 200 and meta.json()["sample"] is True
    scene = client.get(f"/cases/{cid}/scene").json()
    assert scene["case_id"] == cid and len(scene["vehicles"]) == 2
    v = client.get(f"/cases/{cid}/verdict")
    assert v.status_code == 200, v.text
    assert v.json()["status"] in ("ok", "insufficient_evidence")
    # synthetic only: the description names a rendered sample, never a real crash
    assert json.loads((store.FIXTURES_DIR / cid / "case.json").read_text())["sample"] is True
