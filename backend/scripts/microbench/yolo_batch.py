"""(c) YOLO11s ms per frame at batch 1/2/4/8/16 on MPS, 64 frames, median of 5.

Run from backend/: PYTHONPATH=. .venv/bin/python scripts/microbench/yolo_batch.py
Used for the predictions in docs/perf-notes.md (committed as run; machine: see the bench results of the same day).
"""

import time
import statistics
import cv2
from ultralytics import YOLO

cap = cv2.VideoCapture("../samples/left-turn/dashcam.mp4")
fr = []
while len(fr) < 64:
    ok, f = cap.read()
    fr.append(f)
args = dict(classes=[2, 3, 5, 7, 9, 11], conf=0.25, imgsz=1280, device="mps", verbose=False, agnostic_nms=True)
m = YOLO("models/yolo11s.pt")
for b in (1, 2, 4, 8, 16):
    for _ in range(2):
        m.predict(fr[:b], batch=b, **args)
    ts = []
    for _ in range(5):
        t = time.perf_counter()
        for i in range(0, 64, b):
            m.predict(fr[i : i + b], batch=b, **args)
        ts.append((time.perf_counter() - t) / 64)
    print(f"batch {b:2d}: {1000 * statistics.median(ts):.1f} ms per frame")
