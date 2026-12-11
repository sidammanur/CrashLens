"""(b) YOLO11s predict() on one 1280x720 frame, MPS vs CPU, median of 15 after 3 warm-ups.

Run from backend/: PYTHONPATH=. .venv/bin/python scripts/microbench/yolo_device.py
Used for the predictions in docs/perf-notes.md (committed as run; machine: see the bench results of the same day).
"""

import time
import statistics
import cv2
from ultralytics import YOLO

img = None
cap = cv2.VideoCapture("../samples/left-turn/dashcam.mp4")
cap.set(cv2.CAP_PROP_POS_FRAMES, 120)
ok, img = cap.read()
for dev in ("mps", "cpu"):
    m = YOLO("models/yolo11s.pt")
    args = dict(classes=[2, 3, 5, 7, 9, 11], conf=0.25, imgsz=1280, device=dev, verbose=False, agnostic_nms=True)
    for _ in range(3):
        m.predict(img, **args)
    ts = []
    for _ in range(15):
        t = time.perf_counter()
        m.predict(img, **args)
        ts.append(time.perf_counter() - t)
    print(dev, "median ms per predict", round(1000 * statistics.median(ts), 1))
