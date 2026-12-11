"""Camera-type lens priors (dashcam / phone / other) and how the calibration uses them."""

from __future__ import annotations

import io
import math

import pytest

from crashlens import lens


def test_priors_are_diagonal_and_convert_to_the_frame():
    # Dashcam: the previous default, 110 deg horizontal on a 16:9 frame, so nothing changes for dashcams.
    assert lens.hfov_for("dashcam", 1920, 1080) == pytest.approx(110.0, abs=0.05)
    # Phone main camera: a 26 mm-equivalent lens, 79.5 deg on the diagonal, whatever the frame's shape.
    for w, h in ((1920, 1080), (1080, 1920), (4000, 3000)):
        f = math.hypot(w, h) / 2 / math.tan(math.radians(lens.CAMERA_TYPES["phone"]["dfov_deg"] / 2))
        assert lens.hfov_for("phone", w, h) == pytest.approx(math.degrees(2 * math.atan(w / 2 / f)))
    # A portrait phone video gets a narrow horizontal angle, not a landscape one.
    assert lens.hfov_for("phone", 1080, 1920) < lens.hfov_for("phone", 1920, 1080)
    assert lens.hfov_for(None, 1920, 1080) == lens.hfov_for("dashcam", 1920, 1080)


def test_upload_records_the_camera_type_and_calibration_uses_it(tmp_path):
    from fastapi.testclient import TestClient
    from synth import make_video

    from crashlens import api, store
    from crashlens.api import app

    client = TestClient(app)
    clip = make_video(tmp_path / "c.mp4", seconds=2)
    with open(clip, "rb") as fh:
        r = client.post(
            "/cases",
            files={"video": ("c.mp4", fh, "video/mp4")},
            data={"location_type": "multilane_road", "camera_type": "phone"},
        )
    assert r.status_code == 201, r.text
    assert store.load_case(r.json()["case_id"]).camera_type == "phone"
    bad = client.post(
        "/cases",
        files={"video": ("c.mp4", io.BytesIO(b"x"), "video/mp4")},
        data={"location_type": "multilane_road", "camera_type": "drone"},
    )
    assert bad.status_code == 422
    assert api.resolve_hfov(None, "phone", 1080, 1920) == pytest.approx(lens.hfov_for("phone", 1080, 1920))
    assert api.resolve_hfov(95.0, "phone", 1080, 1920) == 95.0  # an explicit lens angle wins
