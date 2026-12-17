"""Correcting a case's location type after upload: recorded like a dispute (what changed, when, the verdict before and
after), re-running only what depends on it (no re-detection), and listed in the exported report."""

import io
import json
import secrets
import shutil
import zipfile

import pytest
from fastapi.testclient import TestClient

from crashlens import store
from crashlens.api import app
from crashlens.pipeline import reconstruct as rc
from synth import make_video
from test_pipeline_r2 import GOOD, _ready_case

client = TestClient(app)


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    return make_video(tmp_path_factory.mktemp("clips") / "crash.mp4")


def _analysed(clip) -> str:
    case = _ready_case(clip)  # uploaded as an intersection with traffic lights
    r = client.post(f"/cases/{case}/calibration", json={**GOOD, "other": {"frame": 5, "u": 120, "v": 130}})
    assert r.status_code == 200
    return case


def test_the_road_template_follows_the_location_type():
    assert rc.TEMPLATES["multilane_road"] == "straight_multilane"
    assert rc.TEMPLATES["intersection_signal"].startswith("intersection")


def test_correcting_the_location_reruns_only_reconstruction_and_records_before_and_after(clip):
    case = _analysed(clip)
    d = store.DATA_DIR / "cases" / case
    det_before = (d / "detections.json").stat().st_mtime_ns
    r = client.post(f"/cases/{case}/location", json={"location_type": "multilane_road"})
    assert r.status_code == 200, r.text
    assert (d / "detections.json").stat().st_mtime_ns == det_before  # detections reused, not re-run
    assert client.get(f"/cases/{case}").json()["location_type"] == "multilane_road"
    log = client.get(f"/cases/{case}/corrections").json()
    assert len(log["corrections"]) == 1
    c = log["corrections"][0]
    assert c["kind"] == "location_type" and c["old"] == "intersection_signal" and c["new"] == "multilane_road"
    assert c["at"].endswith("Z") and "before" in c and "after" in c
    assert log["stage"] in ("done", "failed")


def test_a_correction_must_change_something_and_waits_for_the_analysis(clip):
    case = _ready_case(clip)  # awaiting calibration: nothing to re-run yet
    assert client.post(f"/cases/{case}/location", json={"location_type": "multilane_road"}).status_code == 409
    case = _analysed(clip)
    assert client.post(f"/cases/{case}/location", json={"location_type": "highway"}).status_code == 422
    assert client.post(f"/cases/{case}/location", json={"location_type": "intersection_signal"}).status_code == 400
    assert client.get(f"/cases/{case}/corrections").json()["corrections"] == []


def test_the_exported_report_lists_each_correction():
    cid = "loc-" + secrets.token_hex(3)
    d = store.DATA_DIR / "cases" / cid
    shutil.copytree(store.FIXTURES_DIR / "demo-left-turn", d)
    meta = json.loads((d / "case.json").read_text())
    (d / "case.json").write_text(json.dumps({**meta, "case_id": cid}))
    (d / "corrections.json").write_text(json.dumps([{
        "kind": "location_type", "old": "intersection_signal", "new": "multilane_road", "at": "2026-12-17T10:00:00Z",
        "before": {"status": "ok", "split": {"A": 0.09, "B": 0.91}}, "after": None,
    }]))
    z = zipfile.ZipFile(io.BytesIO(client.get(f"/cases/{cid}/export").content))
    md = z.read("report.md").decode()
    assert "## Corrections" in md
    assert "Location type: intersection with traffic lights → multi-lane road (2026-12-17T10:00:00Z)" in md
    assert json.loads(z.read("report.json"))["corrections"][0]["new"] == "multilane_road"
