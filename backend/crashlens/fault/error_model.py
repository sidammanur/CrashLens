"""The measured error model behind the fault rules' margins (generated from KITTI-TEST by scripts/error_model.py).

Every numeric fact carries `<field>_sigma`, its 1-sigma uncertainty from this model, and the rules engine only fires a
numeric condition that still holds 2 sigma against it. Absolute positions use the total error (frame-to-frame SD and
the per-sequence calibration bias); a change within one track over a window uses only the frame-to-frame part,
decorrelated over the window (a calibration bias shifts the whole track and cancels in a difference). Values between
band centres are interpolated; outside they are held at the nearest band.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
import math
from pathlib import Path

import numpy as np

MODELS = {"auto": json.loads((Path(__file__).with_name("error_model.json")).read_text())}  # KITTI-TEST realistic
_CLICKED = Path(__file__).with_name("error_model_clicked.json")  # AV2 ideal clicks + 3 px jitter
if _CLICKED.is_file():
    MODELS["clicked"] = json.loads(_CLICKED.read_text())
MODEL = MODELS["auto"]
_LANE_PATH = Path(__file__).with_name("lane_error_model.json")  # scripts/lanepos_error.py (AV2 vs HD map)
LANE = json.loads(_LANE_PATH.read_text()) if _LANE_PATH.is_file() else None
_C = np.array([b["centre_m"] for b in MODEL["bands"]])


def _interp(key: str, r: float) -> float:
    return float(np.interp(max(0.0, r), _C, [b[key] for b in MODEL["bands"]]))


def lat_sigma(r: float) -> float:
    """Across-road position of a vehicle at range r (m) from the camera car."""
    return _interp("lat_total", r)


def along_sigma(r: float) -> float:
    """Along-road position of a vehicle at range r (m) from the camera car."""
    return _interp("along_total", r)


def _window_factor(seconds: float) -> float:
    rho = MODEL["rho_per_0.1s"] ** (seconds / 0.1)
    return math.sqrt(max(0.0, 2 * (1 - rho)))


def lat_change_sigma(r: float, seconds: float) -> float:
    """A vehicle's across-road displacement over `seconds` (frame-to-frame error only)."""
    return _interp("lat_sd", r) * _window_factor(seconds)


def ego_speed_sigma(v: float) -> float:
    """The camera car's speed (relative error: a calibration scale error scales speed)."""
    return abs(v) * MODEL["ego_speed_rel_total"]


def ego_speed_change_sigma(v: float) -> float:
    """The camera car's speed with the calibration scale removed (e.g. in a ratio with its own distances)."""
    return abs(v) * MODEL["ego_speed_rel_sd"]


def other_speed_sigma() -> float:
    return MODEL["other_speed_total"]


def lat_bias_drift_sigma(r0: float, r1: float) -> float:
    """The calibration bias's change between ranges r0 and r1 (RMS over the measured sequences): a world-coordinate
    track whose range changes picks this up as a sideways move that never happened."""
    bands = MODEL["bands"]
    seqs = set.intersection(*(set(b.get("lat_bias_by_seq", {})) for b in bands)) if bands else set()
    if not seqs:
        return 0.0

    def at(r: float, s: str) -> float:
        return float(np.interp(r, _C, [b["lat_bias_by_seq"][s] for b in bands]))

    d = [at(r1, s) - at(r0, s) for s in seqs]
    return float(math.sqrt(np.mean(np.square(d))))


MIN_LANE_SAMPLES = 200  # measured samples a distance band needs before its lane-relative error is used


def lane_sigma(r: float) -> float | None:
    """1-sigma of the lane-relative position (lanes) at range r, measured on AV2 against the HD map; None if there is
    no measurement (then lane-relative facts are not used)."""
    if not LANE:
        return None
    bands = [b for b in LANE["bands"] if b.get("sd") is not None and b.get("n", 0) >= MIN_LANE_SAMPLES]
    if not bands:
        return None
    return float(np.interp(max(0.0, r), [b["centre_m"] for b in bands], [b["total"] for b in bands]))


@contextmanager
def use(source: str | None):
    """Use the error model matching a case's calibration source for the facts made inside: "clicked" (user clicks
    snapped to paint) -> the clicked model when it exists; anything else (auto-placed corners, the low-confidence
    fallback, unknown) -> the KITTI-TEST realistic model."""
    global MODEL, _C
    saved = MODEL, _C
    MODEL = MODELS.get("clicked") if source == "clicked" and "clicked" in MODELS else MODELS["auto"]
    _C = np.array([b["centre_m"] for b in MODEL["bands"]])
    try:
        yield MODEL
    finally:
        MODEL, _C = saved
