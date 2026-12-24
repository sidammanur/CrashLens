"""The platform-independent decoder (crashlens/pipeline/decode.py)."""

from pathlib import Path

import cv2
import numpy as np
import pytest

pytest.importorskip("av")
from crashlens.pipeline.decode import Video, yuv420_to_bgr  # noqa: E402

CLIP = Path(__file__).resolve().parents[2] / "samples" / "left-turn" / "dashcam.mp4"


def test_the_fixed_converter_maps_known_colours():
    def one(y, u, v):
        full = lambda n, x: np.full((n, n), x, np.uint8)  # noqa: E731
        return yuv420_to_bgr(full(2, y), full(1, u), full(1, v))[0, 0]

    assert one(16, 128, 128).tolist() == [0, 0, 0]  # limited-range black
    assert one(235, 128, 128).tolist() == [255, 255, 255]  # limited-range white
    b, g, r = one(81, 90, 240).tolist()  # BT.601 red
    assert r > 240 and g < 10 and b < 10


@pytest.mark.skipif(not CLIP.is_file(), reason="sample clip not present")
def test_reads_every_frame_and_a_seek_gives_the_same_picture():
    v = Video(CLIP)
    assert v.isOpened() and v.get(cv2.CAP_PROP_FPS) == 30.0 and v.get(cv2.CAP_PROP_FRAME_COUNT) == 240
    frames = []
    while True:
        ok, f = v.read()
        if not ok:
            break
        frames.append(f)
    assert len(frames) == 240 and frames[0].shape == (720, 1280, 3)
    assert v.set(cv2.CAP_PROP_POS_FRAMES, 37)  # backwards: reopens and decodes forward
    ok, f = v.read()
    assert ok and np.array_equal(f, frames[37])
    v.release()


def test_an_unreadable_file_is_not_opened(tmp_path):
    bad = tmp_path / "x.mp4"
    bad.write_bytes(b"not a video")
    assert Video(bad).isOpened() is False
