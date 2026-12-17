"""Real-footage samples for the viewer, local only: listed from a gitignored config in the data folder
(<data>/local-samples/samples.json). A sample shows only when its case is analysed and its video is the configured
clip (same SHA-256); otherwise it says what's missing. Without the config there are none (a public build)."""

import hashlib
import json
import shutil

from fastapi.testclient import TestClient

from crashlens import store
from crashlens.api import app

client = TestClient(app)


def _config(entries):
    d = store.DATA_DIR / "local-samples"
    d.mkdir(parents=True, exist_ok=True)
    (d / "samples.json").write_text(json.dumps({"samples": entries}))
    return d


def _case_from_fixture(cid: str, sha: str) -> None:
    d = store.DATA_DIR / "cases" / cid
    shutil.copytree(store.FIXTURES_DIR / "demo-red-light", d)
    meta = json.loads((d / "case.json").read_text())
    (d / "case.json").write_text(json.dumps({**meta, "case_id": cid, "sample": False, "evidence_sha256": sha}))
    (d / "status.json").write_text(json.dumps({"stage": "done", "percent": 100.0, "message": "", "updated_at": ""}))


def test_no_config_means_no_real_samples(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    assert client.get("/local-samples").json() == {"configured": False, "samples": []}


def test_a_configured_analysed_clip_is_listed_with_its_verdict(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    d = _config([
        {"slug": "rear", "title": "Rear-end, multi-lane road", "file": "rear.mp4", "case_id": "real1"},
        {"slug": "crash", "title": "Second clip", "file": "crash.mp4", "case_id": None,
         "waiting": "Pick the other vehicle (B)"},
    ])
    (d / "rear.mp4").write_bytes(b"clip bytes")
    _case_from_fixture("real1", hashlib.sha256(b"clip bytes").hexdigest())
    body = client.get("/local-samples").json()
    assert body["configured"] is True
    rear, crash = body["samples"]
    assert rear["kind"] == "real" and rear["case_id"] == "real1" and rear["ready"] is True
    assert rear["caption"] and rear["impact_t"] > 0 and rear["duration_s"] > 0
    assert crash["ready"] is False and crash["reason"] == "Pick the other vehicle (B)"


def test_a_case_of_a_different_video_is_not_shown_as_that_clip(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    d = _config([{"slug": "rear", "title": "Rear", "file": "rear.mp4", "case_id": "real1"}])
    (d / "rear.mp4").write_bytes(b"clip bytes")
    _case_from_fixture("real1", "0" * 64)
    s = client.get("/local-samples").json()["samples"][0]
    assert s["ready"] is False and "different video" in s["reason"]
