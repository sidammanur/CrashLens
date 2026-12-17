"""Vehicle types. Every parameter lives in vehicle_types.yaml (with its source or stated assumption); this module only
loads and looks them up."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

CONFIG = Path(__file__).with_name("vehicle_types.yaml")
DEFAULT = "compact_sedan"


@dataclass(frozen=True)
class VehicleType:
    id: str
    label: str
    length_m: float
    width_m: float
    height_m: float
    contact_to_centre_m: float
    camera_height_m: tuple[float, float, float]  # min, max, typical
    brake_decel_g: tuple[float, float, float]  # min, max, typical
    max_speed_ms: float  # plausibility limits (crashlens/pipeline/plausibility.py)
    max_accel_ms2: float
    max_decel_ms2: float
    articulated: bool
    detector_classes: tuple[str, ...]
    legacy: tuple[str, ...]
    auto_suggest: bool = True


def _load() -> dict[str, VehicleType]:
    raw = yaml.safe_load(CONFIG.read_text())
    return {
        k: VehicleType(
            id=k,
            label=v["label"],
            length_m=float(v["length_m"]),
            width_m=float(v["width_m"]),
            height_m=float(v["height_m"]),
            contact_to_centre_m=float(v["contact_to_centre_m"]),
            camera_height_m=tuple(float(x) for x in v["camera_height_m"]),  # type: ignore[arg-type]
            brake_decel_g=tuple(float(x) for x in v["brake_decel_g"]),  # type: ignore[arg-type]
            max_speed_ms=float(v["max_speed_ms"]),
            max_accel_ms2=float(v["max_accel_ms2"]),
            max_decel_ms2=float(v["max_decel_ms2"]),
            articulated=bool(v["articulated"]),
            detector_classes=tuple(v["detector_classes"]),
            legacy=tuple(v.get("legacy") or ()),
            auto_suggest=bool(v.get("auto_suggest", True)),
        )
        for k, v in raw.items()
    }


TYPES: dict[str, VehicleType] = _load()
# Older ids: the camera car's upload choice (car, suv_pickup, box_truck, semi) and scene types (car, pickup, suv,
# truck, bus, motorcycle). "truck" was the scene type of the YOLO class truck, which had the pickup's size.
_LEGACY = {alias: t.id for t in TYPES.values() for alias in t.legacy} | {"truck": "pickup"}
ALL_IDS = tuple(TYPES) + tuple(a for a in _LEGACY if a not in TYPES)


def normalize(type_id: str | None) -> str:
    """The current id for a type id or a legacy one (None: the default). KeyError for an unknown id."""
    if type_id is None:
        return DEFAULT
    if type_id in TYPES:
        return type_id
    return _LEGACY[type_id]


def get(type_id: str | None) -> VehicleType:
    return TYPES[normalize(type_id)]


def size(type_id: str | None) -> tuple[float, float]:
    t = get(type_id)
    return t.length_m, t.width_m


def camera_height_range(type_id: str | None) -> tuple[float, float]:
    lo, hi, _ = get(type_id).camera_height_m
    return lo, hi


def camera_height_plausible(type_id: str | None, h: float) -> bool:
    lo, hi = camera_height_range(type_id)
    return lo <= h <= hi


# With nothing but the detector's class, each class keeps the size it always had (car 4.5 x 1.8, truck 5.8 x 2.0).
CLASS_DEFAULT = {"car": "compact_sedan", "truck": "pickup", "bus": "bus", "motorcycle": "motorcycle"}
PRIMARY_CLASS_BONUS = 0.05  # tie-break: prefer a type whose usual detector class is this one


def suggest(cls: str, aspect: float | None = None, height_m: float | None = None) -> tuple[str, str]:
    """(type id, why) for a detected vehicle: from its detector class, then the measured height (metres, from the
    box and its distance) or, without one, the box's height/width ratio (rear view). Never final: the user confirms
    or overrides it."""
    cands = [t for t in TYPES.values() if cls in t.detector_classes and t.auto_suggest]
    if not cands:
        return DEFAULT, f"detected as {cls!r}, which no vehicle type lists: the default type"

    def bonus(t: VehicleType) -> float:
        return 0.0 if t.detector_classes[0] == cls else PRIMARY_CLASS_BONUS

    if height_m is not None:
        best = min(cands, key=lambda t: abs(t.height_m - height_m) + bonus(t))
        return best.id, f"detected as {cls!r}, measured about {height_m:.1f} m tall: closest to a {best.label.lower()}"
    if aspect is not None:
        best = min(cands, key=lambda t: abs(t.height_m / t.width_m - aspect) + bonus(t))
        return best.id, f"detected as {cls!r}, box {aspect:.2f}x as tall as wide: closest to a {best.label.lower()}"
    tid = CLASS_DEFAULT.get(cls, cands[0].id)
    return tid, f"detected as {cls!r}; no size measured yet"


def public() -> list[dict]:
    """The list the frontend shows (dropdowns; it maps each id to a 3D model itself)."""
    return [
        {
            "id": t.id,
            "label": t.label,
            "length_m": t.length_m,
            "width_m": t.width_m,
            "height_m": t.height_m,
            "articulated": t.articulated,
        }
        for t in TYPES.values()
    ]
