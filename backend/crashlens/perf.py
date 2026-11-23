"""Performance switches, read from the environment each time they're needed (so a benchmark sets them per run).

Every switch defaults to the original behaviour. See docs/perf-notes.md for what each one does and its measurements.

  CRASHLENS_FRAMES=memory      (a) keep decoded frames in memory for detection (JPEGs are still written for the UI)
  CRASHLENS_DEVICE=auto|cpu|mps (b) YOLO device; auto = mps when available (the original behaviour)
  CRASHLENS_YOLO_BATCH=N       (c) one batched YOLO pass (N frames per call) feeding ByteTrack; 0 = original two passes
  CRASHLENS_COREML=cpu|gpu|ane (d) run YOLO as a Core ML model on that compute unit (FP16 weights)
  CRASHLENS_VEC_PROJ=1         (e) project all of a frame's boxes to the road in one NumPy call
  CRASHLENS_EGO_SCALE=0.5      (f) measure own-motion on frames downscaled by this factor
  CRASHLENS_PIPELINE=1         (g) decode frames and run detection concurrently (bounded queue; needs FRAMES=memory)
"""

from __future__ import annotations

import os


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip().lower()


def memory_frames() -> bool:
    return _env("CRASHLENS_FRAMES") == "memory"


def device() -> str:
    d = _env("CRASHLENS_DEVICE", "auto")
    if d not in ("auto", "cpu", "mps"):
        raise ValueError(f"CRASHLENS_DEVICE must be auto, cpu or mps, not {d!r}")
    if d == "auto":
        import torch

        return "mps" if torch.backends.mps.is_available() else "cpu"
    return d


def yolo_batch() -> int:
    return int(_env("CRASHLENS_YOLO_BATCH", "0") or 0)


def coreml_unit() -> str | None:
    u = _env("CRASHLENS_COREML")
    if u in ("", "0", "off"):
        return None
    if u not in ("cpu", "gpu", "ane"):
        raise ValueError(f"CRASHLENS_COREML must be cpu, gpu or ane, not {u!r}")
    return u


def vec_proj() -> bool:
    return _env("CRASHLENS_VEC_PROJ") in ("1", "true", "on")


def ego_scale() -> float:
    s = float(_env("CRASHLENS_EGO_SCALE", "1") or 1)
    if not 0.2 <= s <= 1.0:
        raise ValueError("CRASHLENS_EGO_SCALE must be between 0.2 and 1")
    return s


def pipelined() -> bool:
    return _env("CRASHLENS_PIPELINE") in ("1", "true", "on")
