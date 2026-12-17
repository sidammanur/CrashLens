"""Lanes per direction: suggested from the lane paint at calibration (the user confirms it), and correctable after the
analysis like the location type: recorded with the verdict before and after, re-running only the reconstruction,
facts and verdict (no re-detection), and listed in the exported report. Not given: the road template's default, so
existing cases and the evaluation are unchanged."""

import io
import json
import secrets
import shutil
import zipfile

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from crashlens import store
from crashlens.api import app
from crashlens.pipeline import lanecount
from synth import make_video
from test_pipeline_r2 import GOOD, _ready_case

client = TestClient(app)


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    return make_video(tmp_path_factory.mktemp("clips") / "crash.mp4")


def _analysed(clip, **calib) -> str:
    case = _ready_case(clip)
    r = client.post(f"/cases/{case}/calibration", json={**GOOD, "other": {"frame": 5, "u": 120, "v": 130}, **calib})
    assert r.status_code == 200
    return case


@pytest.fixture
def seen(monkeypatch):
    """The lanes per direction the pipeline hands to the reconstruction (the synthetic test clip doesn't reconstruct,
    so this checks the wiring, not a scene)."""
    from crashlens.pipeline import run as pipeline_run

    got: list = []
    real = pipeline_run.reconstruct

    def spy(*a, **kw):
        got.append(kw.get("lanes_per_dir"))
        return real(*a, **kw)

    monkeypatch.setattr(pipeline_run, "reconstruct", spy)
    return got


# ---------------------------------------------------------------- the suggestion from the paint
W, H = 1280, 720
VP = (640.0, 300.0)  # vanishing point
NEAR, FAR = 700.0, 480.0


def _road(lines: dict[int, str], road: int = 70) -> tuple[np.ndarray, list[tuple[float, float]]]:
    """A flat road in perspective; painted lines at whole-lane offsets k (A's lane is 0..1), 'white' or 'yellow'.
    Returns the picture and A's lane rectangle (near-left, near-right, far-right, far-left)."""
    img = np.full((H, W, 3), road, np.uint8)
    lane_px = 300.0  # A's lane width at the near row

    def x(k: float, v: float) -> float:
        x_near = 490.0 + k * lane_px
        return VP[0] + (x_near - VP[0]) * (v - VP[1]) / (NEAR - VP[1])

    for k, colour in lines.items():
        bgr = {"white": (230, 230, 230), "yellow": (40, 200, 230), "pale_yellow": (60, 160, 170)}[colour]
        for v in range(int(VP[1]) + 20, H):
            u = int(round(x(k, v)))
            if 0 <= u < W:
                cv2.line(img, (u - 3, v), (u + 3, v), bgr, 1)
    pts = [(x(0, NEAR), NEAR), (x(1, NEAR), NEAR), (x(1, FAR), FAR), (x(0, FAR), FAR)]
    return img, pts


def test_one_lane_each_way_yellow_centre_on_the_left_and_an_edge_line_on_the_right():
    img, pts = _road({0: "yellow", 1: "white"})
    s = lanecount.suggest(img, pts)
    assert s["suggested"] == 1 and s["certain"]


def test_lanes_to_the_right_and_left_count_up_to_the_centre_line():
    img, pts = _road({0: "yellow", 1: "white", 2: "white"})  # a lane to A's right
    assert lanecount.suggest(img, pts)["suggested"] == 2
    img, pts = _road({-1: "yellow", 0: "white", 1: "white", 2: "white"})  # one lane left (before the centre), one right
    s = lanecount.suggest(img, pts)
    assert s["suggested"] == 3 and s["certain"]


def test_yellow_paint_on_light_concrete_is_found_by_its_colour():
    """On a light concrete bridge deck the yellow line is no brighter than the road (grey 151 on 150): only its colour
    shows it. Seen on a real bridge clip, where the centre line read as 'no paint'."""
    img, pts = _road({0: "pale_yellow", 1: "white"}, road=150)
    s = lanecount.suggest(img, pts)
    assert s["lines"]["0"] == "yellow"
    assert s["suggested"] == 1 and s["certain"]


def test_no_centre_line_found_is_a_lower_bound_not_a_guess():
    img, pts = _road({0: "white", 1: "white"})
    s = lanecount.suggest(img, pts)
    assert s["suggested"] == 1 and not s["certain"] and s["reason"]


def test_the_live_calibration_check_returns_the_suggestion(clip):
    case = _ready_case(clip)
    body = client.post(f"/cases/{case}/calibration/check", json=GOOD).json()
    assert set(body["lanes"]) >= {"suggested", "certain", "reason"}


# ---------------------------------------------------------------- confirmed at calibration
def test_not_given_keeps_the_templates_default(clip, seen):
    from crashlens.pipeline.reconstruct import default_lanes

    _analysed(clip)
    assert seen and seen[-1] is None  # the reconstruction falls back to the template's default, as before
    assert default_lanes("intersection_signal") == 1 and default_lanes("multilane_road") == 2


def test_the_confirmed_count_at_calibration_reaches_the_reconstruction(clip, seen):
    _analysed(clip, lanes_per_dir=2)
    assert seen[-1] == 2


# ---------------------------------------------------------------- corrected after the analysis
def test_correcting_the_lanes_reruns_only_reconstruction_and_records_before_and_after(clip, seen):
    case = _analysed(clip)
    d = store.DATA_DIR / "cases" / case
    det_before = (d / "detections.json").stat().st_mtime_ns
    r = client.post(f"/cases/{case}/lanes", json={"lanes_per_dir": 2})
    assert r.status_code == 200, r.text
    assert (d / "detections.json").stat().st_mtime_ns == det_before
    assert seen[-1] == 2  # re-run with the corrected count
    assert json.loads((d / "calibration.json").read_text())["lanes_per_dir"] == 2
    log = client.get(f"/cases/{case}/corrections").json()
    c = log["corrections"][-1]
    assert c["kind"] == "lanes_per_dir" and c["old"] == 1 and c["new"] == 2
    assert c["label"] == "Lanes each way: 1 → 2"
    assert "before" in c and "after" in c


def test_a_lanes_correction_must_change_something_and_stays_in_range(clip):
    case = _ready_case(clip)
    assert client.post(f"/cases/{case}/lanes", json={"lanes_per_dir": 2}).status_code == 409
    case = _analysed(clip)
    assert client.post(f"/cases/{case}/lanes", json={"lanes_per_dir": 0}).status_code == 422
    assert client.post(f"/cases/{case}/lanes", json={"lanes_per_dir": 7}).status_code == 422
    assert client.post(f"/cases/{case}/lanes", json={"lanes_per_dir": 1}).status_code == 400  # already 1


def test_the_exported_report_lists_a_lanes_correction():
    cid = "lanes-" + secrets.token_hex(3)
    d = store.DATA_DIR / "cases" / cid
    shutil.copytree(store.FIXTURES_DIR / "demo-left-turn", d)
    meta = json.loads((d / "case.json").read_text())
    (d / "case.json").write_text(json.dumps({**meta, "case_id": cid}))
    (d / "corrections.json").write_text(json.dumps([{
        "kind": "lanes_per_dir", "old": 2, "new": 1, "at": "2026-12-17T10:00:00Z",
        "before": {"status": "ok", "split": {"A": 0.09, "B": 0.91}}, "after": None,
    }]))
    md = zipfile.ZipFile(io.BytesIO(client.get(f"/cases/{cid}/export").content)).read("report.md").decode()
    assert "- Lanes each way: 2 → 1 (2026-12-17T10:00:00Z)" in md
