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

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def video_io() -> str:
    """The Video I/O section of OpenCV's build information (which FFmpeg it bundles)."""
    info = cv2.getBuildInformation()
    start = info.find("Video I/O")
    return info[start : info.find("\n\n", start)] if start >= 0 else ""


def main() -> None:
    out = {"platform": platform.platform(), "python": sys.version.split()[0], "opencv": cv2.__version__,
           "numpy": np.__version__, "video_io": video_io(), "videos": {}}  # fmt: skip
    for clip in sorted((ROOT / "samples").glob("*/dashcam.mp4")):
        cap = cv2.VideoCapture(str(clip))
        frames = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            frames.append({"md5": hashlib.md5(f.tobytes()).hexdigest(), "mean": round(float(f.mean()), 4)})
        cap.release()
        out["videos"][clip.parent.name] = {"backend": cv2.VideoCapture(str(clip)).getBackendName(), "frames": frames}
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
