"""(e) looped vs vectorised homography projection of 70 boxes; (f) windowed feature tracker at scale 1.0 vs 0.5.

Run from backend/: PYTHONPATH=. .venv/bin/python scripts/microbench/projection_and_ego_scale.py
"""

import dataclasses
import json
import sys
import time

import cv2
import numpy as np

from crashlens.pipeline import reconstruct as rc

sys.path.insert(0, "scripts")
import eval_samples  # noqa: E402

# (e)
H = rc.homography([[400, 600], [880, 600], [760, 420], [520, 420]], 3.66, 12.19)
cam = rc.solve_camera(H, 1280, 720)
pts = np.c_[np.linspace(300, 900, 70), np.linspace(450, 650, 70)]


def loop():
    for p in pts:
        cam.pix_to_ego(p[None, :])


def vec():
    cam.pix_to_ego(pts)


for f in (loop, vec):
    ts = []
    for _ in range(200):
        t = time.perf_counter()
        f()
        ts.append(time.perf_counter() - t)
    print(f.__name__, f"{1e6 * np.median(ts):.0f} us per 70 boxes")

# (f)
truth = json.load(open("../samples/left-turn/truth.json"))
cap = cv2.VideoCapture("../samples/left-turn/dashcam.mp4")
g = []
while len(g) < 60:
    ok, fr = cap.read()
    g.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
clicks, w, length = eval_samples.clicks(truth, 0.0, np.random.default_rng(1), 0.0)
cam = rc.solve_camera(rc.homography(clicks, w, length), 1280, 720)
for s in (1.0, 0.5):
    c = cam if s == 1 else rc.scaled_camera(cam, s)
    roi = rc.ground_roi(c)
    wins = [g[i : i + 7] for i in range(0, 54, 6)]
    if s != 1:
        wins = [[cv2.resize(x, (c.width, c.height), interpolation=cv2.INTER_AREA) for x in w_] for w_ in wins]
    ts = []
    for _ in range(3):
        t = time.perf_counter()
        r = [rc.ego_window_features(w_, c, roi) for w_ in wins]
        ts.append(time.perf_counter() - t)
    print(
        f"scale {s}: {1000 * min(ts) / len(wins):.1f} ms per 0.2 s window; windows accepted {sum(x.ok for x in r)}/{len(wins)}"
    )
