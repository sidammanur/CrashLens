"""One way to turn a video into pictures, the same on every platform (docs/redesign/ci-samples-investigation.md).

OpenCV's wheels bundle different FFmpeg builds on macOS and Linux, and its colour conversion (swscale) and seeking
differ between them: the same clip gave slightly different pixels, which moved car B by metres in a reconstruction.
Here PyAV decodes each frame to its raw YUV planes (H.264 decoding is bit-exact), and one fixed integer converter
below makes the BGR picture. Frames are always decoded in order (a seek decodes forward from the start), so frame
n is the same picture everywhere.

`Video` answers the few VideoCapture calls the pipeline makes (read, grab, set/get POS_FRAMES, FPS, FRAME_COUNT,
isOpened, release), so call sites only change how they open the file.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def yuv420_to_bgr(y: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """BT.601 limited range (what OpenCV's FFmpeg path used for these files), in fixed-point integers, with each
    chroma sample covering its 2x2 block: no floating point and no platform-specific code, so the result is
    identical everywhere."""
    h, w = y.shape
    uu = np.repeat(np.repeat(u.astype(np.int32) - 128, 2, axis=0), 2, axis=1)[:h, :w]
    vv = np.repeat(np.repeat(v.astype(np.int32) - 128, 2, axis=0), 2, axis=1)[:h, :w]
    yy = (y.astype(np.int32) - 16) * 298 + 128
    out = np.empty((h, w, 3), np.uint8)
    out[..., 0] = np.clip((yy + 516 * uu) >> 8, 0, 255)
    out[..., 1] = np.clip((yy - 100 * uu - 208 * vv) >> 8, 0, 255)
    out[..., 2] = np.clip((yy + 409 * vv) >> 8, 0, 255)
    return out


def _planes(frame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The Y, U and V planes of a decoded frame as uint8 arrays (converted to yuv420p first if it isn't)."""
    if frame.format.name != "yuv420p":
        frame = frame.reformat(format="yuv420p")
    w, h = frame.width, frame.height
    cw, ch = (w + 1) // 2, (h + 1) // 2

    def plane(i: int, pw: int, ph: int) -> np.ndarray:
        p = frame.planes[i]
        return np.frombuffer(p, np.uint8).reshape(-1, p.line_size)[:ph, :pw]

    return plane(0, w, h), plane(1, cw, ch), plane(2, cw, ch)


class Video:
    """Sequential, platform-independent frames from a video file."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        self._container = None
        self._frames = None
        self._pos = 0  # the index of the next frame read() returns
        self.fps = 0.0
        self.frame_count = 0
        try:
            self._open()
        except Exception:  # noqa: BLE001 - unreadable file: isOpened() is False, as with VideoCapture
            self._container = None

    def _open(self) -> None:
        import av

        if self._container is not None:
            self._container.close()
        self._container = av.open(self.path)
        stream = self._container.streams.video[0]
        rate = stream.average_rate or stream.guessed_rate
        self.fps = float(rate) if rate else 0.0
        n = stream.frames
        if not n and stream.duration and stream.time_base and self.fps:
            n = int(round(float(stream.duration * stream.time_base) * self.fps))
        self.frame_count = int(n or 0)
        self._frames = self._container.decode(stream)
        self._pos = 0

    def isOpened(self) -> bool:  # noqa: N802 - the VideoCapture name
        return self._container is not None

    def _next(self):
        if self._frames is None:
            return None
        try:
            f = next(self._frames)
        except (StopIteration, Exception):  # noqa: BLE001 - end of file or a damaged tail: no more frames
            return None
        self._pos += 1
        return f

    def grab(self) -> bool:
        """Decode the next frame without making a picture of it."""
        return self._next() is not None

    def read(self) -> tuple[bool, np.ndarray | None]:
        f = self._next()
        return (False, None) if f is None else (True, yuv420_to_bgr(*_planes(f)))

    def read_yuv(self) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
        f = self._next()
        return None if f is None else tuple(p.copy() for p in _planes(f))

    def set(self, prop: int, value: float) -> bool:
        if prop != cv2.CAP_PROP_POS_FRAMES or self._container is None:
            return False
        target = max(0, int(value))
        if target < self._pos:
            self._open()
        while self._pos < target:
            if not self.grab():
                return False
        return True

    def get(self, prop: int) -> float:
        if prop == cv2.CAP_PROP_FPS:
            return self.fps
        if prop == cv2.CAP_PROP_FRAME_COUNT:
            return float(self.frame_count)
        if prop == cv2.CAP_PROP_POS_FRAMES:
            return float(self._pos)
        return 0.0

    def release(self) -> None:
        if self._container is not None:
            self._container.close()
        self._container = None
        self._frames = None


def open_video(path: str | Path) -> Video:
    return Video(path)
