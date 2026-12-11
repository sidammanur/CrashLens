"""Long recordings: accepted, the crash is found among other jolts, and an excerpt is cropped around it."""

import cv2
import pytest
from fastapi.testclient import TestClient

from crashlens.api import app
from crashlens.pipeline import video as vid
from crashlens.pipeline.ingest import LONG_VIDEO_S
from synth import make_video

client = TestClient(app)


@pytest.fixture(scope="module")
def long_clip(tmp_path_factory):
    # 75 s drive: a pothole at 20 s, the crash at 60 s
    return make_video(tmp_path_factory.mktemp("clips") / "long.mp4", seconds=75.0, shake_at=60.0, bumps=(20.0,))


def _upload(path):
    r = client.post(
        "/cases",
        data={"location_type": "intersection_signal"},
        files={"video": ("long.mp4", path.read_bytes(), "video/mp4")},
    )
    assert r.status_code == 201, r.text
    return r.json()["case_id"]


def test_long_recording_is_accepted_and_cropped_around_the_crash(long_clip):
    assert 75.0 > LONG_VIDEO_S
    case = _upload(long_clip)
    st = client.get(f"/cases/{case}/status").json()
    assert st["stage"] == "awaiting_impact", st
    info = client.get(f"/cases/{case}/video-info").json()
    imp = info["impact"]
    assert imp["auto_t"] == pytest.approx(60.0, abs=0.3)
    ts = [c["t"] for c in imp["candidates"]]
    assert ts[0] == pytest.approx(60.0, abs=0.3)  # strongest first
    assert any(abs(t - 20.0) < 0.5 for t in ts)  # the pothole is offered too
    crop = imp["crop"]
    assert crop["start_s"] == pytest.approx(imp["auto_t"] - vid.CROP_BEFORE_S, abs=0.05)
    assert crop["end_s"] == pytest.approx(imp["auto_t"] + vid.CROP_AFTER_S, abs=0.05)
    r = client.get(f"/cases/{case}/crop.mp4")
    assert r.status_code == 200 and r.headers["content-type"] == "video/mp4"
    assert len(info["thumbs"]) <= vid.MAX_THUMBS


def test_crop_is_a_playable_excerpt_of_the_right_length(long_clip, tmp_path):
    out = tmp_path / "c.mp4"
    vid.write_crop(long_clip, 30.0, 50.0, 65.0, out)
    cap = cv2.VideoCapture(str(out))
    n, fps = cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    assert n / fps == pytest.approx(15.0, abs=0.2)


def test_confirming_another_moment_recrops_there(long_clip):
    case = _upload(long_clip)
    assert client.post(f"/cases/{case}/impact", json={"t": 20.0}).status_code == 200
    crop = client.get(f"/cases/{case}/video-info").json()["impact"]["crop"]
    assert crop["around_t"] == pytest.approx(20.0) and crop["start_s"] == pytest.approx(10.0)


def test_short_clips_are_not_cropped(tmp_path):
    case = _upload(make_video(tmp_path / "short.mp4"))
    assert client.get(f"/cases/{case}/video-info").json()["impact"]["crop"] is None
    assert client.get(f"/cases/{case}/crop.mp4").status_code == 404


def test_thumb_rate_scales_down_for_long_videos():
    assert vid.thumb_rate(8) == 2.0
    assert vid.thumb_rate(20 * 60) * 20 * 60 == pytest.approx(vid.MAX_THUMBS)
