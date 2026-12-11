"""Lens priors by camera type, asked at upload ("What recorded the video?").

The prior is a field of view on the frame's diagonal, so it fits landscape, portrait and 4:3 frames alike; the
calibration turns it into a horizontal angle for the actual frame. It is used when the lane has no dashes to measure
(the "width only" calibration) and as the fallback whenever the focal length can't be measured from the corners. A lens
angle the user picks explicitly always wins.

  dashcam  117.2 deg diagonal: 110 deg horizontal on a 16:9 frame, the app's previous default (dashcams unchanged)
  phone    79.5 deg diagonal: a phone's main camera, a 26 mm-equivalent lens (2 * atan(21.63 / 26))
  other    90 deg diagonal: tuned on KITTI-TUNE only (validation/kitti_split.json), the value with the lowest sum of
           own-speed and position median errors over 70-100 deg; KITTI's own camera is 84 deg. Checked on KITTI-TEST
           and Argoverse 2, never tuned on them.
"""

from __future__ import annotations

import math

_DASHCAM_DFOV = 2 * math.degrees(math.atan(math.tan(math.radians(55.0)) * math.hypot(16, 9) / 16))
CAMERA_TYPES: dict[str, dict] = {
    "dashcam": {"label": "Dashcam", "dfov_deg": _DASHCAM_DFOV},
    "phone": {"label": "Phone", "dfov_deg": 2 * math.degrees(math.atan(math.hypot(36, 24) / 2 / 26))},
    "other": {"label": "Other or not sure", "dfov_deg": 90.0},
}
DEFAULT_TYPE = "dashcam"


def focal_px(camera_type: str | None, width: int, height: int) -> float:
    dfov = CAMERA_TYPES[camera_type or DEFAULT_TYPE]["dfov_deg"]
    return math.hypot(width, height) / 2 / math.tan(math.radians(dfov) / 2)


def hfov_for(camera_type: str | None, width: int, height: int) -> float:
    """The horizontal lens angle (degrees) the camera type implies for a width x height frame."""
    return math.degrees(2 * math.atan(width / 2 / focal_px(camera_type, width, height)))
