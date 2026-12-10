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
    model: str
    articulated: bool
    detector_classes: tuple[str, ...]
    legacy: tuple[str, ...]


def _load() -> dict[str, VehicleType]:
    raw = yaml.safe_load(CONFIG.read_text())
    return {k: VehicleType(id=k, label=v["label"], length_m=float(v["length_m"]), width_m=float(v["width_m"]),
                           height_m=float(v["height_m"]), contact_to_centre_m=float(v["contact_to_centre_m"]),
                           camera_height_m=tuple(float(x) for x in v["camera_height_m"]),  # type: ignore[arg-type]
                           brake_decel_g=tuple(float(x) for x in v["brake_decel_g"]),  # type: ignore[arg-type]
                           model=v["model"], articulated=bool(v["articulated"]),
                           detector_classes=tuple(v["detector_classes"]), legacy=tuple(v.get("legacy") or ()))
            for k, v in raw.items()}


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


def public() -> list[dict]:
    """The list the frontend shows (dropdowns, 3D models)."""
    return [{"id": t.id, "label": t.label, "length_m": t.length_m, "width_m": t.width_m, "height_m": t.height_m,
             "model": t.model, "articulated": t.articulated} for t in TYPES.values()]
