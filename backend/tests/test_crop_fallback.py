"""Cropping a long recording when OpenCV has no H.264 encoder (the Linux opencv-python wheels ship without one):
fall back to the system ffmpeg (libx264), called as a separate program; with neither, a clear error says how to
install ffmpeg."""

from __future__ import annotations

import json
import shutil
import stat
import sys

import cv2
import pytest

from crashlens.pipeline import video as vid
from synth import make_video


class _Closed:
    """An OpenCV VideoWriter that failed to open (no H.264 encoder)."""

    def isOpened(self) -> bool:  # noqa: N802 - OpenCV's name
        return False

    def release(self) -> None:
        pass


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    return make_video(tmp_path_factory.mktemp("clips") / "c.mp4", seconds=20.0)


@pytest.fixture
def no_opencv_h264(monkeypatch):
    monkeypatch.setattr(vid, "_opencv_writer", lambda *a, **k: _Closed())


def _fake_ffmpeg(tmp_path):
    """A stand-in ffmpeg that records its arguments and writes a non-empty output file."""
    log = tmp_path / "ffmpeg_args.json"
    exe = tmp_path / "ffmpeg"
    exe.write_text(
        f"#!{sys.executable}\n"
        "import json, pathlib, sys\n"
        f"pathlib.Path({str(log)!r}).write_text(json.dumps(sys.argv[1:]))\n"
        "pathlib.Path(sys.argv[-1]).write_bytes(b'fake mp4')\n"
    )
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    return exe, log


def test_without_opencv_h264_the_crop_is_encoded_by_ffmpeg(clip, tmp_path, no_opencv_h264, monkeypatch):
    exe, log = _fake_ffmpeg(tmp_path)
    monkeypatch.setattr(vid, "find_ffmpeg", lambda: str(exe))
    out = tmp_path / "crop.mp4"
    vid.write_crop(clip, 30.0, 5.0, 12.0, out)
    assert out.read_bytes() == b"fake mp4"
    args = json.loads(log.read_text())
    assert args[args.index("-ss") + 1] == "5.000" and args[args.index("-t") + 1] == "7.000"
    assert args[args.index("-i") + 1] == str(clip)
    assert args[args.index("-c:v") + 1] == "libx264" and args[args.index("-pix_fmt") + 1] == "yuv420p"
    assert "-an" in args and "+faststart" in args  # no audio (as before), playable while loading
    assert "scale='min(1280,iw)':-2" in args[args.index("-vf") + 1]  # at most 1280 wide, even height


def test_with_neither_encoder_the_error_says_how_to_install_ffmpeg(clip, tmp_path, no_opencv_h264, monkeypatch):
    monkeypatch.setattr(vid, "find_ffmpeg", lambda: None)
    with pytest.raises(vid.VideoError) as e:
        vid.write_crop(clip, 30.0, 5.0, 12.0, tmp_path / "crop.mp4")
    msg = str(e.value)
    assert "ffmpeg" in msg and "brew install ffmpeg" in msg and "apt install ffmpeg" in msg
    assert not (tmp_path / "crop.mp4").exists()


def test_a_failing_ffmpeg_is_reported_not_hidden(clip, tmp_path, no_opencv_h264, monkeypatch):
    exe = tmp_path / "ffmpeg"
    exe.write_text(f"#!{sys.executable}\nimport sys\nsys.stderr.write('Unknown encoder libx264')\nsys.exit(1)\n")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setattr(vid, "find_ffmpeg", lambda: str(exe))
    with pytest.raises(vid.VideoError, match="libx264"):
        vid.write_crop(clip, 30.0, 5.0, 12.0, tmp_path / "crop.mp4")


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed (CI installs it)")
def test_the_real_ffmpeg_fallback_makes_a_playable_excerpt_of_the_right_length(clip, tmp_path, no_opencv_h264):
    out = tmp_path / "crop.mp4"
    vid.write_crop(clip, 30.0, 5.0, 12.0, out)
    cap = cv2.VideoCapture(str(out))
    n, fps = cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    assert n / fps == pytest.approx(7.0, abs=0.2)
