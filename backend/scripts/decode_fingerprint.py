"""Per-frame fingerprints of the sample videos as OpenCV decodes them here, plus the decoder build, so two machines
(the Mac that made the samples, CI's Linux runner) can be compared frame by frame.

    python scripts/decode_fingerprint.py > fingerprint.json
"""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import cv2  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def video_io() -> str:
    """The Video I/O section of OpenCV's build information (which FFmpeg it bundles)."""
    info = cv2.getBuildInformation()
    start = info.find("Video I/O")
    return info[start : info.find("\n\n", start)] if start >= 0 else ""


def main() -> None:
    import av

    out = {"pyav": av.__version__, "platform": platform.platform(), "python": sys.version.split()[0],
           "opencv": cv2.__version__,
           "numpy": np.__version__, "video_io": video_io(), "videos": {}}  # fmt: skip
    from crashlens.pipeline.decode import Video, yuv420_to_bgr

    for clip in sorted((ROOT / "samples").glob("*/dashcam.mp4")):
        md5 = lambda a: hashlib.md5(np.ascontiguousarray(a).tobytes()).hexdigest()  # noqa: E731
        cap = cv2.VideoCapture(str(clip))  # OpenCV's BGR, through its bundled FFmpeg's swscale
        raw = cv2.VideoCapture(str(clip), cv2.CAP_FFMPEG)  # OpenCV's decoder output before any colour conversion
        raw.set(cv2.CAP_PROP_CONVERT_RGB, 0)  # yuv420p comes back as its Y plane
        pyav = Video(clip)
        frames = []
        while True:
            ok, f = cap.read()
            ok_raw, y = raw.read()
            yuv = pyav.read_yuv()
            if not ok:
                break
            frames.append({"md5": md5(f), "mean": round(float(f.mean()), 4), "y_opencv": md5(y) if ok_raw else None,
                           "yuv_pyav": md5(np.concatenate([p.ravel() for p in yuv])) if yuv else None,
                           "bgr_fixed": md5(yuv420_to_bgr(*yuv)) if yuv else None})  # fmt: skip
        cap.release()
        raw.release()
        pyav.release()
        out["videos"][clip.parent.name] = {"backend": cv2.VideoCapture(str(clip)).getBackendName(), "frames": frames}
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
