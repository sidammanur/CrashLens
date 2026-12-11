"""Edited / broadcast composites are detected before analysis and must be cropped to the road camera (Section 3).

The composite here is built from this repo's own rendered sample (no third-party footage), mirroring the layout of
the WHAS11 bridge clip: a road panel bottom-centre, a second camera view above it, and blurred, enlarged copies of
the picture filling both sides.
"""

from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from crashlens.api import app
from crashlens.pipeline import layout

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
client = TestClient(app)


def _composite(src: Path, out: Path, seconds: float = 8.0) -> Path:
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    vw = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (1280, 720))
    for _ in range(int(seconds * fps)):
        ok, f = cap.read()
        if not ok:
            break
        canvas = np.zeros((720, 1280, 3), np.uint8)
        side = cv2.GaussianBlur(cv2.resize(f, (1280 * 2, 720 * 2))[360:1080, 640:1920], (0, 0), 18)
        canvas[:] = side
        canvas[0:360, 320:960] = cv2.resize(cv2.flip(f, 1)[0:360, :], (640, 360))  # a second camera view
        canvas[360:720, 320:960] = cv2.resize(f, (640, 360))  # the road camera
        vw.write(canvas)
    vw.release()
    cap.release()
    return out


@pytest.fixture(scope="module")
def composite(tmp_path_factory):
    return _composite(SAMPLES / "left-turn" / "dashcam.mp4", tmp_path_factory.mktemp("lay") / "composite.mp4")


def test_composite_is_multi_view_with_the_road_panel_suggested(composite):
    r = layout.detect(composite, "x")
    assert r["kind"] == "multi_view" and layout.needs_crop(r)
    c = r["suggested_crop"]
    assert abs(c["x"] - 320) <= 4 and abs(c["y"] - 360) <= 4 and abs(c["w"] - 640) <= 6 and abs(c["h"] - 360) <= 6


@pytest.mark.parametrize("name", ["left-turn", "rear-end"])
def test_a_single_dashcam_view_needs_no_crop(name):
    r = layout.detect(SAMPLES / name / "dashcam.mp4", "x")
    assert r["kind"] == "single_view" and not layout.needs_crop(r)  # rear-end: a level horizon is not a split


def test_composite_is_refused_until_cropped_to_the_road_camera(composite):
    r = client.post(
        "/cases",
        data={"location_type": "intersection_signal"},
        files={"video": ("composite.mp4", composite.read_bytes(), "video/mp4")},
    )
    case = r.json()["case_id"]
    assert client.get(f"/cases/{case}/layout").json()["kind"] == "multi_view"
    r = client.post(f"/cases/{case}/impact", json={"t": 5.0})
    assert r.status_code == 422 and r.json()["detail"] == layout.REFUSAL
    r = client.post(f"/cases/{case}/impact", json={"t": 5.0, "road_view": {"x": 320, "y": 360, "w": 640, "h": 360}})
    assert r.status_code == 200
    frames = client.get(f"/cases/{case}/frames-info").json()
    assert frames["frames"]  # extracted from the crop
    det = client.get(f"/cases/{case}/detections").json()
    assert (det["width"], det["height"]) == (640, 360)
    outside = {"t": 5.0, "road_view": {"x": 900, "y": 360, "w": 640, "h": 360}}
    assert client.post(f"/cases/{case}/impact", json=outside).status_code == 422
