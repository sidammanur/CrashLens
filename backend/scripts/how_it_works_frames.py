"""The landing's "How it works" frames, from real output only: one frame of the red-light sample as recorded, and the
same frame with what CrashLens measured drawn on it (the lane lines from the calibration clicks, and car B's tracked
box from the sample's readings.json at that moment). The third image, the 3D scene from driver A's seat at the same
moment, is a screenshot of the app's own viewer (see docs/redesign/STATUS.md).

    .venv/bin/python scripts/how_it_works_frames.py
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[2]
MARKS = ROOT / "backend/fixtures/how-it-works/marks.json"
OUT = ROOT / "frontend/public/landing/how"
LANE = (0, 184, 245)  # BGR of the site's lane yellow, #F5B800
CAR_B = (25, 63, 191)  # BGR of car B, #BF3F19


def frame_at(video: Path, t: float):
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, img = cap.read()
    cap.release()
    if not ok:
        raise SystemExit(f"no frame at {t} s in {video}")
    return img


def extend(p, q, y_to):
    """The point on the line p-q at height y_to (image coordinates)."""
    (x1, y1), (x2, y2) = p, q
    return (x1 + (x2 - x1) * (y_to - y1) / (y2 - y1), y_to)


def main() -> None:
    m = json.loads(MARKS.read_text())
    sample = ROOT / "frontend/public/samples" / m["sample"]
    img = frame_at(sample / "footage.mp4", m["t"])
    h, w = img.shape[:2]
    sx, sy = w / 1280, h / 720  # the clicks are in 1280x720 pixels
    marked = img.copy()
    nl, nr, fr, fl = [(x * sx, y * sy) for x, y in m["points"]]
    for near, far in ((nl, fl), (nr, fr)):  # the two lane lines, from the bottom of the frame to the far clicks
        a = extend(near, far, h - 1)
        cv2.line(marked, (int(a[0]), int(a[1])), (int(far[0]), int(far[1])), LANE, max(2, w // 320), cv2.LINE_AA)
    for x, y in (nl, nr, fr, fl):
        cv2.circle(marked, (int(x), int(y)), max(4, w // 200), LANE, -1, cv2.LINE_AA)
    frames = json.loads((sample / "readings.json").read_text())["frames"]
    box = min(frames, key=lambda f: abs(f["t"] - m["t"])).get("b")
    if box:
        x0, y0, x1, y1 = box
        p0, p1 = (int(x0 * w), int(y0 * h)), (int(x1 * w), int(y1 * h))
        cv2.rectangle(marked, p0, p1, CAR_B, max(2, w // 320), cv2.LINE_AA)
    c = int(w * m["crop_left"])  # the same crop as the 3D screenshot (the Compare divider can't go fully left)
    OUT.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(OUT / "recorded.jpg"), img[:, c:], [cv2.IMWRITE_JPEG_QUALITY, 82])
    cv2.imwrite(str(OUT / "marked.jpg"), marked[:, c:], [cv2.IMWRITE_JPEG_QUALITY, 82])
    print("wrote", OUT / "recorded.jpg", OUT / "marked.jpg")


if __name__ == "__main__":
    main()
