"""The measured error model behind the fault rules' margins (generated from KITTI-TEST by scripts/error_model.py).

Every numeric fact carries `<field>_sigma`, its 1-sigma uncertainty from this model, and the rules engine only fires a
numeric condition that still holds 2 sigma against it. Absolute positions use the total error (frame-to-frame SD and
the per-sequence calibration bias); a change within one track over a window uses only the frame-to-frame part,
decorrelated over the window (a calibration bias shifts the whole track and cancels in a difference). Values between
band centres are interpolated; outside they are held at the nearest band.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

MODEL = json.loads((Path(__file__).with_name("error_model.json")).read_text())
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
