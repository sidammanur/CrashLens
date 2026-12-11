"""Burned-in dashcam overlay: the camera's own speed reading and a posted-limit display, read by local OCR.

Many dashcams stamp their GPS speed on the video ("40 mph"); some fleet cameras also show the posted limit
("LIMIT 35"). Read on-device with Apple's Vision framework (pyobjc, macOS only; no network). Where it isn't
available, `available()` is False and nothing is read: the pipeline behaves as before.

The parsing is pure text-and-box logic, separate from the OCR engine, so it is tested on any platform. A reading
is only accepted when it is unambiguous: a number with its unit next to it, or "LIMIT" followed by a plausible US
limit. An OCR slip such as "LIMIT 3E" is rejected, never guessed.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Sequence

import numpy as np

KMH_TO_MPH = 0.621371
MIN_CONF = 0.5  # Vision's own confidence for a text box
SAMPLE_EVERY_S = 0.5


@dataclass
class Box:
    text: str
    conf: float
    x: float  # pixels, top-left origin
    y: float
    w: float
    h: float


_UNIT = re.compile(r"^(mph|km/?h|kph)$", re.I)
_NUM = re.compile(r"^\d{1,3}$")
_INLINE = re.compile(r"^(\d{1,3})\s*(mph|km/?h|kph)$", re.I)
_LIMIT = re.compile(r"\blimit\s*:?\s*(\d{2,3})\b", re.I)


def _to_mph(v: float, unit: str) -> float:
    return v if unit.lower() == "mph" else v * KMH_TO_MPH


def _near(a: Box, b: Box) -> bool:
    """b is the unit label of number a: just below it (stacked) or just right of it (same line)."""
    # OCR boxes of stacked text often overlap by a fraction of a pixel: allow up to 30 % of the text height
    below = -0.3 * a.h <= b.y - (a.y + a.h) <= 1.5 * a.h and abs((b.x + b.w / 2) - (a.x + a.w / 2)) <= max(a.w, b.w)
    right = -0.3 * a.h <= b.x - (a.x + a.w) <= 2.0 * a.h and abs((b.y + b.h / 2) - (a.y + a.h / 2)) <= a.h
    return below or right


def parse_speed(boxes: Sequence[Box]) -> tuple[float, str] | None:
    """The overlay's own speed (mph, raw unit), or None if there's no unambiguous reading."""
    good = [b for b in boxes if b.conf >= MIN_CONF and "limit" not in b.text.lower()]
    found = []
    for b in good:
        m = _INLINE.match(b.text.strip())
        if m:
            found.append((_to_mph(float(m.group(1)), m.group(2)), m.group(2)))
    for a in good:
        if not _NUM.match(a.text.strip()):
            continue
        units = [u for u in good if _UNIT.match(u.text.strip()) and _near(a, u)]
        if len(units) == 1:
            found.append((_to_mph(float(a.text), units[0].text.strip()), units[0].text.strip()))
    vals = {round(v, 1) for v, _ in found}
    if len(vals) != 1:  # none, or two different speeds on screen: ambiguous
        return None
    v, unit = found[0]
    return (v, unit) if 0 <= v < 160 else None


def parse_limit(boxes: Sequence[Box]) -> int | None:
    """A posted-limit display ("LIMIT 35", "SPEED LIMIT 35"): US limits are multiples of 5 from 5 to 85 mph."""
    good = [b for b in boxes if b.conf >= MIN_CONF]
    vals = []
    for b in good:
        m = _LIMIT.search(b.text)
        if m:
            vals.append(int(m.group(1)))
    for a in good:  # "LIMIT" with the number in its own box just below or right
        if a.text.strip().lower().endswith("limit"):
            vals += [int(n.text) for n in good if _NUM.match(n.text.strip()) and _near(a, n)]
    vals = [v for v in vals if 5 <= v <= 85 and v % 5 == 0]
    return vals[0] if len(set(vals)) == 1 else None


def consensus_limit(
    readings: Sequence[int | None], min_votes: int = 3, min_share: float = 0.6
) -> tuple[int | None, str]:
    got = [r for r in readings if r is not None]
    if not got:
        return None, f"0/{len(readings)}"
    v, k = Counter(got).most_common(1)[0]
    ok = k >= min_votes and k >= min_share * len(got)
    return (v if ok else None), f"{k}/{len(readings)}"


# ------------------------------------------------------------------ OCR engine (Apple Vision, optional)
def available() -> bool:
    try:
        import Quartz  # noqa: F401
        import Vision  # noqa: F401
    except Exception:  # noqa: BLE001 - not macOS, or pyobjc-framework-Vision not installed
        return False
    return True


def recognize(img_bgr: np.ndarray) -> list[Box]:
    """Text boxes in a BGR image, recognised on-device by Apple Vision."""
    import cv2
    import Quartz
    import Vision
    from Foundation import NSData

    ok, png = cv2.imencode(".png", img_bgr)
    if not ok:
        return []
    data = NSData.dataWithBytes_length_(png.tobytes(), len(png))
    src = Quartz.CGImageSourceCreateWithData(data, None)
    cg = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)
    H, W = img_bgr.shape[:2]
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    req.setUsesLanguageCorrection_(False)
    handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(cg, None)
    handler.performRequests_error_([req], None)
    out = []
    for r in req.results() or []:
        c = r.topCandidates_(1)[0]
        bb = r.boundingBox()  # normalised, bottom-left origin
        out.append(
            Box(
                str(c.string()),
                float(c.confidence()),
                bb.origin.x * W,
                (1 - bb.origin.y - bb.size.height) * H,
                bb.size.width * W,
                bb.size.height * H,
            )
        )
    return out


def read_frames(frames: Sequence[tuple[float, np.ndarray]], sha: str) -> dict:
    """OCR sampled analysis frames [(clip t, BGR image)] -> overlay.json payload."""
    if not available():
        return {
            "evidence_sha256": sha,
            "available": False,
            "engine": None,
            "samples": [],
            "limit_mph": None,
            "limit_votes": "0/0",
            "speed_readings": 0,
        }
    samples = []
    for t, img in frames:
        boxes = recognize(img)
        sp = parse_speed(boxes)
        samples.append(
            {
                "t": round(float(t), 3),
                "speed_mph": None if sp is None else round(sp[0], 1),
                "unit_raw": None if sp is None else sp[1],
                "limit_mph": parse_limit(boxes),
                "text": [b.text for b in boxes if b.conf >= MIN_CONF][:12],
            }
        )
    limit, votes = consensus_limit([s["limit_mph"] for s in samples])
    return {
        "evidence_sha256": sha,
        "available": True,
        "engine": "apple-vision",
        "samples": samples,
        "limit_mph": limit,
        "limit_votes": votes,
        "speed_readings": sum(s["speed_mph"] is not None for s in samples),
    }


def speed_at(overlay: dict | None, t0: float, t1: float) -> list[float]:
    """Overlay speed readings (mph) in [t0, t1] of clip time."""
    if not overlay or not overlay.get("available"):
        return []
    return [s["speed_mph"] for s in overlay["samples"] if s["speed_mph"] is not None and t0 <= s["t"] <= t1]


def check(
    overlay: dict | None,
    track_t: np.ndarray,
    track_speed_ms: np.ndarray,
    t_end: float,
    max_disagree: float = 0.15,
    usable: np.ndarray | None = None,
) -> dict | None:
    """Reconstructed own speed vs the overlay over the clip before t_end: median of each and the disagreement.
    With `usable` (per track sample: measured or short-gap), only overlay readings at times where the own speed was
    measured are compared; an assumed speed is never validated (or blamed) against the overlay."""

    def ok(tq: float) -> bool:
        if usable is None:
            return True
        k = max(0, int(np.searchsorted(track_t, tq + 1e-6)) - 1)
        return bool(usable[k])

    pts = [
        (s["t"], s["speed_mph"])
        for s in (overlay or {}).get("samples", [])
        if s["speed_mph"] is not None and s["t"] < t_end and ok(s["t"])
    ]
    if len(pts) < 3:
        return None
    ts = np.array([t for t, _ in pts])
    ov = np.array([v for _, v in pts])
    rec = np.interp(ts, track_t, track_speed_ms) * 2.23694  # the reconstruction at the overlay's own times
    o, r = float(np.median(ov)), float(np.median(rec))
    dis = abs(r - o) / o if o > 1 else None
    # The same comparison over the last 2 s before the impact (the window the facts use): a whole-clip median can
    # hide a disagreement there.
    near = ts >= t_end - 2.0
    near_res = None
    if near.sum() >= 2:
        on, rn = float(np.median(ov[near])), float(np.median(rec[near]))
        dn = abs(rn - on) / on if on > 1 else None
        near_res = {
            "overlay_mph_median": round(on, 1),
            "reconstructed_mph_median": round(rn, 1),
            "readings": int(near.sum()),
            "disagreement": None if dn is None else round(dn, 3),
        }
    worst = max([d for d in (dis, near_res and near_res["disagreement"]) if d is not None], default=None)
    return {
        "overlay_mph_median": round(o, 1),
        "reconstructed_mph_median": round(r, 1),
        "readings": len(pts),
        "disagreement": None if dis is None else round(dis, 3),
        "near_impact": near_res,
        "flagged": bool(worst is not None and worst > max_disagree),
        "max_disagreement": max_disagree,
    }


SCALE_LIMITS = (0.5, 2.0)


def scale_factor(overlay: dict | None, track_t: np.ndarray, track_speed_ms: np.ndarray, t_end: float) -> float | None:
    """Opt-in "scale calibrated from overlay speed": the factor that makes the reconstructed own speed match the
    overlay (overlay median / reconstructed median before t_end). None without >= 3 readings or outside
    SCALE_LIMITS (a factor that large means something other than the rectangle's length is wrong)."""
    c = check(overlay, track_t, track_speed_ms, t_end)
    if c is None or c["reconstructed_mph_median"] <= 1:
        return None
    k = c["overlay_mph_median"] / c["reconstructed_mph_median"]
    return round(k, 4) if SCALE_LIMITS[0] <= k <= SCALE_LIMITS[1] else None
