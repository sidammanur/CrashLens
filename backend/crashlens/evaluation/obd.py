"""OBD-II speed logs (CSV from a Bluetooth OBD-II logger app) and their alignment to a dashcam video.

Supported: a wide CSV with a header row, one time column and one speed column. Columns are found by name
(time/seconds/timestamp; speed/vss/km/h/mph) unless given explicitly. Time may be seconds (any origin),
HH:MM:SS(.fff), or an ISO date-time. Speed units come from the column name (km/h, kph, mph, m/s) unless given.

Alignment: video_time = log_time - log_t_at_sync + video_t_at_sync. Pick one event you can see in both:
- recommended: the moment the car starts rolling from a full stop (log speed leaves 0; the scene starts to move),
  or a tap on the logger's on-screen marker filmed by the dashcam;
- or, if both clocks are trustworthy, a fixed offset: the log time at video t = 0.
The alignment is never fitted to the pipeline's own speed estimate: that would hide exactly the error we measure.
Known limits: OBD speed is quantised to 1 km/h, often updates at 1-5 Hz, and can lag the wheels by 0.1-0.5 s.
"""

from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path

import numpy as np

_TIME = re.compile(r"(^|[^a-z])(time|seconds|sec|timestamp|t)([^a-z]|$)", re.I)
_SPEED = re.compile(r"speed|vss", re.I)
_TO_MS = {"km/h": 1 / 3.6, "kph": 1 / 3.6, "kmh": 1 / 3.6, "mph": 0.44704, "m/s": 1.0}


def _units(name: str) -> str | None:
    low = name.lower().replace(" ", "")
    for u in ("km/h", "kph", "kmh", "mph", "m/s"):
        if u in low:
            return u
    return None


def _parse_time(values: list[str]) -> np.ndarray:
    try:
        return np.array([float(v) for v in values])
    except ValueError:
        pass
    out = []
    for v in values:
        v = v.strip()
        try:
            out.append(datetime.fromisoformat(v).timestamp())
            continue
        except ValueError:
            pass
        hms = v.split(":")
        if len(hms) == 3:
            out.append(int(hms[0]) * 3600 + int(hms[1]) * 60 + float(hms[2]))
            continue
        raise ValueError(f"unrecognised time value {v!r}; pass --time-col with seconds")
    return np.array(out)


def load_log(path: Path, time_col: str | None = None, speed_col: str | None = None,
             units: str | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(log time in seconds from the first row, speed in m/s). Rows with a missing speed are dropped."""
    text = Path(path).read_text(encoding="utf-8-sig")
    dialect = csv.Sniffer().sniff(text.splitlines()[0], delimiters=",;\t")
    rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    if not rows:
        raise ValueError("empty log")
    cols = list(rows[0].keys())
    tc = time_col or next((c for c in cols if _TIME.search(c)), None)
    sc = speed_col or next((c for c in cols if _SPEED.search(c)), None)
    if tc is None or sc is None:
        raise ValueError(f"couldn't find time/speed columns in {cols}; pass them explicitly")
    u = units or _units(sc)
    if u not in _TO_MS:
        raise ValueError(f"unknown speed units for column {sc!r}; pass units (km/h, mph or m/s)")
    good = [r for r in rows if (r.get(sc) or "").strip() not in ("", "-", "NaN")]
    t = _parse_time([r[tc] for r in good])
    v = np.array([float(r[sc]) for r in good]) * _TO_MS[u]
    order = np.argsort(t, kind="stable")
    t, v = t[order], v[order]
    return t - t[0], v


def to_video_time(log_t: np.ndarray, *, offset_s: float | None = None,
                  sync: tuple[float, float] | None = None) -> np.ndarray:
    """offset_s: log time (s from the first row) at video t = 0. sync: (video_t, log_t) of one shared event."""
    if (offset_s is None) == (sync is None):
        raise ValueError("give exactly one of offset_s or sync")
    if sync is not None:
        video_t, log_t_event = sync
        return log_t - log_t_event + video_t
    return log_t - offset_s


def speed_at(video_t_log: np.ndarray, speed_log: np.ndarray, times: np.ndarray) -> np.ndarray:
    """OBD speed at the given video times (linear interpolation); NaN outside the log."""
    out = np.interp(times, video_t_log, speed_log)
    out[(times < video_t_log[0]) | (times > video_t_log[-1])] = np.nan
    return out
