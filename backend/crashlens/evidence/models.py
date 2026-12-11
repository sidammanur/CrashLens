"""What the user enters about each evidence item. Nothing is ever read into these automatically: extracted text only
pre-fills a form, and every field is confirmed by the user before it is saved."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field, field_validator, model_validator

from . import cr3

Vehicle = Literal["A", "B"]

# ---------------------------------------------------------------- photos: structured tags, no AI interpretation
DamageZone = Literal["front_left", "front", "front_right", "right_side", "rear_right", "rear", "rear_left", "left_side"]


class DamageTag(BaseModel):
    tag: Literal["damage"] = "damage"
    vehicle: Vehicle
    zone: DamageZone  # clicked on the top-down car diagram


class SignTag(BaseModel):
    tag: Literal["sign"] = "sign"
    sign: Literal["stop_sign", "yield_sign", "signal_left_arrow", "left_turn_yield_on_green", "speed_limit"]
    governs: Vehicle  # which vehicle's approach it controls
    speed_mph: float | None = Field(default=None, ge=5, le=85)

    @model_validator(mode="after")
    def _limit(self) -> "SignTag":
        if self.sign == "speed_limit" and self.speed_mph is None:
            raise ValueError("a speed limit sign needs its speed (speed_mph)")
        return self


class RoadTag(BaseModel):
    tag: Literal["road"] = "road"
    condition: Literal["wet", "dry", "construction", "debris"]


PhotoTag = Annotated[Union[DamageTag, SignTag, RoadTag], Field(discriminator="tag")]


class PhotoAnnotation(BaseModel):
    tags: list[PhotoTag] = Field(min_length=1, max_length=20)


# ---------------------------------------------------------------- police report (CR-3 fields, see cr3.py)
class PoliceUnit(BaseModel):
    unit: int = Field(ge=1, le=20)  # UNIT NUM.
    vehicle: Vehicle | None = None  # which of the case's vehicles this unit is (the user maps it)
    contributing: list[int] = Field(default_factory=list)  # CONTRIBUTING (code sheet item 38)
    may_have_contributed: list[int] = Field(default_factory=list)  # MAY HAVE CNTRB. (item 38)
    veh_year: str | None = None
    veh_make: str | None = None
    veh_model: str | None = None
    veh_color: str | None = None
    # personal data: redacted from exports unless the user includes it
    plate: str | None = None  # LP NUM.
    driver_name: str | None = None  # NAME: LAST, FIRST, MIDDLE
    driver_dob: str | None = None  # DOB
    driver_address: str | None = None  # ADDRESS
    driver_license: str | None = None  # DL/ID NUM.

    @field_validator("contributing", "may_have_contributed")
    @classmethod
    def _codes(cls, v: list[int]) -> list[int]:
        bad = [c for c in v if c not in cr3.FACTORS]
        if bad:
            raise ValueError(f"not a CR-3 contributing-factor code (item 38): {bad}")
        return v


class PoliceCharge(BaseModel):
    unit: int = Field(ge=1, le=20)  # UNIT NUM.
    charge: str = Field(min_length=1, max_length=200)  # CHARGE (as written, e.g. "FTYROW TURNING LEFT TRC 545.152")
    citation_number: str | None = Field(default=None, max_length=60)  # CITATION/REFERENCE NUM. (personal data)


class PoliceReportAnnotation(BaseModel):
    units: list[PoliceUnit] = Field(min_length=1, max_length=20)
    charges: list[PoliceCharge] = Field(default_factory=list)
    narrative: str = Field(default="", max_length=10000)  # INVESTIGATORS NARRATIVE OPINION OF WHAT HAPPENED
    diagram: str = Field(default="", max_length=4000)  # FIELD DIAGRAM - NOT TO SCALE (described in words)
    weather: int | None = None  # item 40
    light: int | None = None  # item 41
    surface: int | None = None  # item 45
    crash_time: str | None = None  # crash date and time (local, ISO), as on the report
    investigator: str | None = None  # personal data

    @field_validator("crash_time")
    @classmethod
    def _time(cls, v: str | None) -> str | None:
        if v is not None:
            datetime.fromisoformat(v)
        return v

    @model_validator(mode="after")
    def _consistent(self) -> "PoliceReportAnnotation":
        nums = [u.unit for u in self.units]
        if len(set(nums)) != len(nums):
            raise ValueError("each unit number appears once")
        mapped = [u.vehicle for u in self.units if u.vehicle]
        if len(set(mapped)) != len(mapped):
            raise ValueError("two units are mapped to the same vehicle: map each of A and B to one unit at most")
        for c in self.charges:
            if c.unit not in nums:
                raise ValueError(f"a charge names unit {c.unit}, which isn't in the report")
        for name, codes in (("weather", cr3.WEATHER), ("light", cr3.LIGHT), ("surface", cr3.SURFACE)):
            v = getattr(self, name)
            if v is not None and v not in codes:
                raise ValueError(f"{name}: not a CR-3 code")
        return self


# ---------------------------------------------------------------- witness statement
WitnessAction = Literal[
    "turned_left",
    "ran_red_light",
    "ran_stop_sign",
    "speeding",
    "changed_lanes",
    "crossed_centre_line",
    "followed_too_closely",
    "had_green",
    "had_red",
    "other",
]


class WitnessObservation(BaseModel):
    vehicle: Vehicle
    action: WitnessAction
    detail: str = Field(default="", max_length=500)


class WitnessAnnotation(BaseModel):
    where: str = Field(min_length=1, max_length=500)  # where the witness was
    saw: str = Field(default="", max_length=5000)  # what they saw, in their words
    observations: list[WitnessObservation] = Field(default_factory=list, max_length=20)
    name: str | None = None  # personal data


ANNOTATION_FOR = {"photo": PhotoAnnotation, "police_report": PoliceReportAnnotation, "witness": WitnessAnnotation}
PERSONAL_FIELDS = {
    "police_report": ("investigator",),
    "police_unit": ("plate", "driver_name", "driver_dob", "driver_address", "driver_license"),
    "police_charge": ("citation_number",),
    "witness": ("name",),
}
