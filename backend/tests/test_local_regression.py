"""Regression cases on real footage that is never committed (the WHAS11 bridge clip, case 93f4f89d95d1).

Run with `make test-local` (CRASHLENS_LOCAL=1); skipped when the footage isn't on this machine. They run the real
detector and the whole pipeline (~1-2 minutes).
"""

import os
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from crashlens.pipeline import perception

REAL_DETECTOR = perception.DETECTOR  # captured before conftest swaps in the empty detector
CASE = Path(__file__).resolve().parents[1] / "data" / "cases" / "93f4f89d95d1"
IMPACT_T = 5.718  # confirmed impact (source seconds)
ROAD = {"x": 320, "y": 360, "w": 640, "h": 360}  # the road camera's panel
CLICKS = [[543.46, 666.98], [736.84, 666.54], [663.10, 515.18], [613.34, 518.84]]  # the user's clicks (full frame)
PICKUP_TAP = {"frame": 48, "u": 228.0, "v": 188.0}  # centre of the blue pickup on frame 48, crop coordinates

pytestmark = pytest.mark.skipif(not (os.environ.get("CRASHLENS_LOCAL") and (CASE / "original.mp4").is_file()),
                                reason="local footage regression (make test-local)")


@pytest.fixture
def real_detector(monkeypatch):
    monkeypatch.setattr(perception, "DETECTOR", REAL_DETECTOR)


def _upload(client) -> str:
    with open(CASE / "original.mp4", "rb") as fh:
        r = client.post("/cases", files={"video": ("original.mp4", fh, "video/mp4")},
                        data={"location_type": "multilane_road", "user_vehicle": "A", "vehicle_type": "semi"})  # "I was in a truck"
    r.raise_for_status()
    return r.json()["case_id"]


def test_uncropped_broadcast_is_refused_with_the_layout_reason(tmp_path):
    from crashlens.pipeline import layout, run

    client = TestClient(__import__("crashlens.api", fromlist=["app"]).app)
    case = _upload(client)
    r = client.post(f"/cases/{case}/impact", json={"t": IMPACT_T})
    assert r.status_code == 422 and "multi-view broadcast layout" in r.json()["detail"]
    assert "Crop to the road camera" in r.json()["detail"]
    # the case analysed before layout detection existed: reconstruction refuses instead of using the composite
    old = tmp_path / "old"
    shutil.copytree(CASE, old, ignore=shutil.ignore_patterns("debug", "layout.json"))
    run.reconstruct_and_judge(old)
    st = (old / "status.json").read_text()
    assert layout.REFUSAL.split(" (")[0] in st and "multi-view broadcast layout" in st


def test_cropped_with_the_pickup_as_b_never_blames_a(real_detector):
    client = TestClient(__import__("crashlens.api", fromlist=["app"]).app)
    case = _upload(client)
    assert client.post(f"/cases/{case}/impact", json={"t": IMPACT_T, "road_view": ROAD}).status_code == 200
    assert client.get(f"/cases/{case}/status").json()["stage"] == "awaiting_calibration"
    pts = [[u - ROAD["x"], v - ROAD["y"]] for u, v in CLICKS]
    r = client.post(f"/cases/{case}/calibration", json={"points": pts, "width_m": 3.66, "length_m": 12.19, "other": PICKUP_TAP,
                                                         "left_line": "centre"})  # the near-left click is on the yellow line
    assert r.status_code == 200, r.text
    st = client.get(f"/cases/{case}/status").json()
    assert st["stage"] in ("done", "failed"), st
    if st["stage"] == "failed":
        return  # refusing is acceptable; blaming A is not
    v = client.get(f"/cases/{case}/verdict").json()
    fired = {(f["rule_id"], f["charges"]) for f in v["fired_rules"]}
    assert ("follow_too_close", "A") not in fired  # the crop experiment's wrong verdict must never come back
    assert ("left_of_center", "A") not in fired  # A stayed in its lane
    if v["split"]:
        assert v["split"]["A"] < 0.5, (v["split"], fired)  # B over the centre line, or abstain: never A at fault


CASE2 = Path(__file__).resolve().parents[1] / "data" / "cases" / "9dcb2c13cac3"  # the user's recalibration of the clip


@pytest.mark.skipif(not (CASE2 / "original.mp4").is_file(), reason="local footage regression")
def test_recalibrated_bridge_case_draws_no_invented_start_and_judges_on_measured_samples(tmp_path, real_detector):
    import json
    import shutil

    from crashlens import known_clips, store
    from crashlens.pipeline import run

    store.DATA_DIR = tmp_path
    known_clips.build = lambda *a, **k: None
    dst = tmp_path / "cases" / CASE2.name
    shutil.copytree(CASE2, dst, ignore=shutil.ignore_patterns("debug"))
    for f in ("scene.json", "facts.json", "recon.json"):
        (dst / f).unlink(missing_ok=True)
    run.reconstruct_and_judge(dst)
    assert json.loads((dst / "status.json").read_text())["stage"] == "done"
    scene = json.loads((dst / "scene.json").read_text())
    b = scene["vehicles"][1]["track"]
    first = next(p for p in b if p["kind"] == "measured")
    before = [p for p in b if p["t"] < first["t"]]
    assert all(abs(p["x"] - first["x"]) < 0.05 for p in before), "B must not slide in sideways from off the road"
    for f in json.loads((dst / "facts.json").read_text()):
        s = f["evidence"].get("samples")
        assert s is None or s.get("assumed", 0) == 0, (f["type"], f["actor"], s)
    from crashlens.fault.engine import evaluate
    from crashlens.fault.rules import load_rules
    from crashlens.schemas import Fact

    res = evaluate([Fact.model_validate(f) for f in json.loads((dst / "facts.json").read_text())], load_rules(), "A")
    if res.split is not None:  # never a hard 100/0 with a zero-width range on this evidence
        assert res.confidence == "low" and res.split_range.B[0] < res.split_range.B[1]


@pytest.mark.skipif(not (CASE2 / "original.mp4").is_file(), reason="local footage regression")
def test_bridge_case_rerun_as_a_semi_gets_a_plausible_camera_height_and_never_blames_a(tmp_path, real_detector):
    """The bridge clip was uploaded as a car, which made its 4.04 m camera height implausible (lens assumed). As a
    semi with trailer, the height is inside the semi's prior and the lens is measured from the road. Measured on
    2026-12-10: 3.55 m, focal 315 px, B's footprint 0.28 m over the centre line (sigma 0.27 m) -> insufficient
    evidence (as a car: B 100% at low confidence)."""
    import json
    import shutil

    from crashlens import known_clips, store, vehicles
    from crashlens.fault.engine import evaluate
    from crashlens.fault.rules import load_rules
    from crashlens.pipeline import run
    from crashlens.schemas import Fact

    store.DATA_DIR = tmp_path
    known_clips.build = lambda *a, **k: None
    dst = tmp_path / "cases" / CASE2.name
    shutil.copytree(CASE2, dst, ignore=shutil.ignore_patterns("debug"))
    meta = json.loads((dst / "case.json").read_text())
    (dst / "case.json").write_text(json.dumps({**meta, "vehicle_type": "semi_trailer"}))
    for f in ("scene.json", "facts.json", "recon.json"):
        (dst / f).unlink(missing_ok=True)
    run.reconstruct_and_judge(dst)
    assert json.loads((dst / "status.json").read_text())["stage"] == "done"
    rec = json.loads((dst / "recon.json").read_text())
    lo, hi = vehicles.camera_height_range("semi_trailer")
    assert rec["focal_source"] == "homography" and lo <= rec["camera_height_m"] <= hi, rec["camera_height_m"]
    assert not any("implausible" in w for w in rec["warnings"])
    assert json.loads((dst / "scene.json").read_text())["vehicles"][0]["size"] == [21.0, 2.59]
    res = evaluate([Fact.model_validate(f) for f in json.loads((dst / "facts.json").read_text())], load_rules(), "A")
    assert res.split is None or res.split.A < 0.5  # never the camera vehicle at fault on this evidence
