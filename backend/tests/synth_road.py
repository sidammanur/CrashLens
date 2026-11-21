"""Exact synthetic dashcam frames for geometry tests: a pinhole camera moving over a textured flat road.

The ground texture is warped into each frame with the true ground->image homography, so the reconstruction
math (homography, camera recovery, ego-motion, box projection) can be checked against exact answers.
"""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np

PX_PER_M = 20
TEX_X = (-20.0, 20.0)
TEX_Y = (-30.0, 160.0)


def texture(seed: int = 3) -> np.ndarray:
    rng = np.random.default_rng(seed)
    w = int((TEX_X[1] - TEX_X[0]) * PX_PER_M)
    h = int((TEX_Y[1] - TEX_Y[0]) * PX_PER_M)
    tex = rng.integers(40, 200, (h, w), dtype=np.uint8)
    tex = cv2.GaussianBlur(tex, (0, 0), 1.2)
    tex = cv2.addWeighted(tex, 0.6, cv2.GaussianBlur(rng.integers(0, 255, (h, w), dtype=np.uint8), (0, 0), 8), 0.4, 0)
    return cv2.cvtColor(tex, cv2.COLOR_GRAY2BGR)


def tex_to_world() -> np.ndarray:
    """Texture pixel (col, row) -> world metres (x, y); row 0 is the far (max y) edge."""
    s = 1 / PX_PER_M
    return np.array([[s, 0, TEX_X[0]], [0, -s, TEX_Y[1]], [0, 0, 1]])


class Cam:
    def __init__(self, width=960, height=540, hfov=100.0, h=1.3, pitch_deg=2.0, ahead=0.9):
        self.w, self.h_px = width, height
        self.f = (width / 2) / math.tan(math.radians(hfov) / 2)
        self.height, self.pitch, self.ahead = h, math.radians(pitch_deg), ahead

    def basis(self, x, y, heading):
        cam = np.array([x + self.ahead * math.cos(heading), y + self.ahead * math.sin(heading), self.height])
        fh = np.array([math.cos(heading), math.sin(heading), 0.0])
        right = np.array([math.sin(heading), -math.cos(heading), 0.0])
        f = fh * math.cos(self.pitch) + np.array([0, 0, -math.sin(self.pitch)])
        up = np.cross(right, f)
        return cam, right, up, f

    def project(self, pose, P) -> np.ndarray:
        cam, right, up, f = self.basis(*pose)
        d = np.atleast_2d(P) - cam
        xc, yc, zc = d @ right, d @ up, d @ f
        return np.c_[self.w / 2 + self.f * xc / zc, self.h_px / 2 - self.f * yc / zc]

    def ground_h(self, pose) -> np.ndarray:
        """World ground (x, y, 1) -> image homography."""
        cam, right, up, f = self.basis(*pose)
        K = np.array([[self.f, 0, self.w / 2], [0, -self.f, self.h_px / 2], [0, 0, 1]])
        R = np.vstack([right, up, f])
        t = -R @ cam
        return K @ np.c_[R[:, 0], R[:, 1], t]

    def render(self, pose, tex) -> np.ndarray:
        Hm = self.ground_h(pose) @ tex_to_world()
        return cv2.warpPerspective(tex, Hm, (self.w, self.h_px), flags=cv2.INTER_LINEAR, borderValue=(90, 90, 90))

    def bbox(self, pose, cx, cy, heading, size=(4.5, 1.8), height=1.5):
        L, W = size
        c, s = math.cos(heading), math.sin(heading)
        pts = []
        for dx in (-L / 2, L / 2):
            for dy in (-W / 2, W / 2):
                for z in (0.0, height):
                    pts.append([cx + dx * c - dy * s, cy + dx * s + dy * c, z])
        uv = self.project(pose, np.array(pts))
        return float(uv[:, 0].min()), float(uv[:, 1].min()), float(uv[:, 0].max()), float(uv[:, 1].max())


def write_frames(d: Path, cam: Cam, poses, tex) -> list[Path]:
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for k, pose in enumerate(poses):
        p = d / f"{k:03d}.jpg"
        cv2.imwrite(str(p), cam.render(pose, tex), [cv2.IMWRITE_JPEG_QUALITY, 92])
        out.append(p)
    return out
