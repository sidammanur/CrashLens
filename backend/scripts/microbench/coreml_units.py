"""(d) Core ML FP16 ms per frame per compute unit + agreement with PyTorch-MPS boxes (IoU>=0.7, same class); needs
make coreml-export. The GPU unit aborts the process on macOS 26.6.2 / coremltools 9.0: run one unit per process.

Run from backend/: PYTHONPATH=. .venv/bin/python scripts/microbench/coreml_units.py
Used for the predictions in docs/perf-notes.md (committed as run; machine: see the bench results of the same day).
"""

import time
import statistics
import functools
import cv2
import coremltools as ct
from ultralytics import YOLO

cap = cv2.VideoCapture("../samples/left-turn/dashcam.mp4")
fr = []
while len(fr) < 90:
    ok, f = cap.read()
    fr.append(f)
fr = fr[::3]
args = dict(classes=[2, 3, 5, 7, 9, 11], conf=0.25, imgsz=1280, verbose=False, agnostic_nms=True)


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


ref = YOLO("models/yolo11s.pt")
refb = [ref.predict(f, device="mps", **args)[0].boxes for f in fr]
orig = ct.models.MLModel
UNITS = {"cpu": ct.ComputeUnit.CPU_ONLY, "gpu": ct.ComputeUnit.CPU_AND_GPU, "ane": ct.ComputeUnit.CPU_AND_NE}
for name, unit in UNITS.items():
    ct.models.MLModel = functools.partial(orig, compute_units=unit)
    m = YOLO("models/yolo11s.mlpackage", task="detect")
    for f in fr[:3]:
        m.predict(f, **{**args, "imgsz": [736, 1280]})
    ts = []
    matched = total = 0
    for f, rb in zip(fr, refb):
        t = time.perf_counter()
        r = m.predict(f, **{**args, "imgsz": [736, 1280]})[0]
        ts.append(time.perf_counter() - t)
        for a, ca in zip(rb.xyxy.tolist(), rb.cls.tolist()):
            total += 1
            matched += any(iou(a, b) >= 0.7 and ca == cb for b, cb in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist()))
    print(
        f"coreml {name}: {1000 * statistics.median(ts):.1f} ms/frame; recall of PyTorch boxes (IoU>=0.7, same class) "
        f"{matched}/{total}"
    )
ct.models.MLModel = orig
