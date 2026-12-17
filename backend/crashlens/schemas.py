"""Locked data contracts shared by every pipeline stage and the web app.

Mirrors frontend/src/types.ts. Change both together.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, Field

from . import vehicles

Actor = Literal["A", "B"]


def _known_vehicle_type(v: str) -> str:
    if v not in vehicles.ALL_IDS:
        raise ValueError(f"unknown vehicle type {v!r}; one of {', '.join(vehicles.TYPES)}")
    return v


# A type id from crashlens/vehicle_types.yaml, or a legacy id that maps to one (cases saved before the list existed).
VehicleTypeId = Annotated[str, AfterValidator(_known_vehicle_type)]
SignalState = Literal["red", "yellow", "green", "green_arrow", "unknown"]


# ---------------------------------------------------------------- scene.json

LocationType = Literal["intersection_signal", "intersection_stop", "multilane_road", "parking_lot"]

class TrackSample(BaseModel):
    t: float
    x: float
    y: float
    heading: float  # radians, atan2(vy, vx)
    speed: float  # m/s
    sigma: float  # 1-sigma position uncertainty, m
    # measured (a detection), interpolated (a gap <= 0.3 s between measurements) or assumed (outside the measured
    # span, a longer gap, or the post-impact model). None in scenes written before sample types existed.
    kind: Literal["measured", "interpolated", "assumed", "unreliable"] | None = None  # unreliable: implausible
    # Position across the camera car's lane from the lane paint (pipeline/lanepos.py), in lanes: 0..1 = A's lane at
    # the clip start, increasing to the right. Free of the calibration's scale error. None where no paint was found.
    lane: float | None = None


class Vehicle(BaseModel):
    id: Actor
    type: VehicleTypeId
    size: tuple[float, float]  # length, width (m)
    color: str
    track: list[TrackSample]
    # Presentation only (3D replay): the body colour sampled from the video (#rrggbb), None when uncertain or never in
    # view (the camera car). Facts never read it.
    paint: str | None = None


class OtherRoadUser(BaseModel):
    """Presentation only (3D replay): a tracked road user besides A and B, where it was seen. Facts never read it."""

    track_id: int
    cls: str  # detector class: car, truck, bus, motorcycle, person
    type: str  # replay model: a vehicle type id, or "pedestrian"
    size: tuple[float, float]
    paint: str | None = None
    track: list[TrackSample]


class SignalPhase(BaseModel):
    t: float
    s: SignalState


class Signal(BaseModel):
    id: str
    pos: tuple[float, float]
    faces: Actor
    states: list[SignalPhase]


class Road(BaseModel):
    template: Literal[
        "straight_multilane",
        "intersection_signal_4way",
        "intersection_stop_4way",
        "t_junction",
        "parking_aisle",
    ]
    lanes_per_dir: int = Field(ge=1)
    centre_line_x: float | None = None  # scene x of the centre line (user-confirmed), None if unknown
    lane_width_m: float = Field(gt=0)
    stop_line_offset_m: float = 7.5


class Impact(BaseModel):
    t: float
    pos: tuple[float, float]
    type: Literal["rear_end", "sideswipe", "angle", "head_on"]
    closing_speed: float  # m/s
    contact: dict[Actor, str]


class Scene(BaseModel):
    case_id: str
    evidence_sha256: str
    fps: int
    duration_s: float
    clip_offset_s: float = 0.0
    road: Road
    signals: list[Signal]
    vehicles: list[Vehicle]
    impact: Impact
    others: list[OtherRoadUser] = Field(default_factory=list)  # presentation only (3D replay)


# ---------------------------------------------------------------- facts
FactSource = Literal["video", "user_claim", "dispute", "police_report", "photo", "witness"]
FactStatus = Literal["measured", "contested", "corrected"]


class Fact(BaseModel):
    id: str
    actor: Actor
    type: str
    t: float
    value: dict[str, Any]
    confidence: float = Field(ge=0.0, le=1.0)
    source: FactSource = "video"
    evidence: dict[str, Any] = Field(default_factory=dict)
    status: FactStatus = "measured"
    # When contested, the competing version is kept here (nothing is overwritten).
    alternative: dict[str, Any] | None = None


# ---------------------------------------------------------------- case
class CaseMeta(BaseModel):
    case_id: str
    evidence_sha256: str
    received_at: str  # ISO-8601 UTC, "Z" suffix
    location_type: LocationType
    user_vehicle: Actor = "A"
    description: str = ""
    posted_limit_mph: float | None = None
    weather: str | None = None
    surface: Literal["dry", "wet"] | None = None
    sample: bool = False
    vehicle_type: VehicleTypeId = "compact_sedan"  # the camera vehicle (A): its size and camera-height prior
    # What recorded the video: sets the lens prior (crashlens/lens.py). Cases saved before the question: dashcam.
    camera_type: Literal["dashcam", "phone", "other"] = "dashcam"


# ---------------------------------------------------------------- verdict (Slice 1)
EvidenceType = Literal["second_video", "photo", "witness", "user_word", "police_report"]
DisputeOutcome = Literal["flipped", "contested"]
DISCLAIMER = "An evidence summary, not legal advice or an official fault determination."


class Split(BaseModel):
    A: float
    B: float


class SplitRange(BaseModel):
    A: tuple[float, float]
    B: tuple[float, float]


class FiredRule(BaseModel):
    rule_id: str
    title: str
    statute: str
    statute_url: str
    charges: Actor
    primary: bool
    weight: float
    confidence: float
    causation: float
    contribution: float
    explanation: str
    fact_ids: list[str]
    basis: Literal["video", "evidence"] = "video"  # evidence: rests on a police report, photo or witness, not the video
    basis_note: str | None = None  # e.g. "based on police report, not measured from video"


class Recovery(BaseModel):
    user_vehicle: Actor
    fault_pct: int
    barred: bool
    recoverable_pct: int
    explanation: str
    statute: str
    statute_url: str


class DisputeRecord(BaseModel):
    id: int
    fact_id: str
    actor: Actor
    old_value: dict[str, Any]
    new_value: dict[str, Any]
    evidence_type: EvidenceType
    evidence_confidence: float
    evidence_sha256: str | None = None  # the attached evidence item it rests on (its SHA-256), if any
    outcome: DisputeOutcome
    old_split: float | None  # Fault_A before / after
    new_split: float | None
    note: str | None = None
    created_at: str  # ISO-8601 UTC, "Z" suffix


class DisputeRequest(BaseModel):
    fact_id: str
    new_value: dict[str, Any]
    evidence_type: EvidenceType
    note: str | None = Field(default=None, max_length=1000)
    evidence_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class Verdict(BaseModel):
    case_id: str
    evidence_sha256: str
    status: Literal["ok", "insufficient_evidence"]
    user_vehicle: Actor
    split: Split | None
    split_range: SplitRange | None
    scores: Split
    fired_rules: list[FiredRule]
    facts: list[Fact]  # effective facts (disputes applied)
    recovery: Recovery | None
    disputes: list[DisputeRecord]
    # every rule x driver: fired or not, and exactly why (Section 4.1)
    diagnostics: list[dict[str, Any]] = Field(default_factory=list)
    # "low": weak primary evidence, or the outcome hinges on a fact within its own measurement error (T-03)
    confidence_level: Literal["normal", "low"] = "normal"
    confidence_reasons: list[str] = Field(default_factory=list)
    narrative: str | None = None
    # outside evidence (evidence/facts.py): where it disagrees with the video (both values; the video's stays) and
    # where it agrees; and the verdict from the video alone, to show what the evidence changed
    conflicts: list[dict[str, Any]] = Field(default_factory=list)
    corroborations: list[dict[str, Any]] = Field(default_factory=list)
    video_only: dict[str, Any] | None = None
    disclaimer: str = DISCLAIMER


class DisputeResponse(BaseModel):
    dispute: DisputeRecord
    verdict: Verdict


# ---------------------------------------------------------------- real-video pipeline (Slice R1)
Stage = Literal[
    "uploaded",
    "queued",
    "analyzing",
    "awaiting_impact",
    "extracting",
    "awaiting_calibration",
    "detecting",
    "tracking",
    "reconstructing",
    "judging",
    "done",
    "failed",
]


class Status(BaseModel):
    stage: Stage
    percent: float  # 0-100 within the current stage
    message: str
    updated_at: str


class UploadResponse(BaseModel):
    case_id: str
    evidence_sha256: str
    received_at: str


class ImpactSignal(BaseModel):
    t: float | None  # None: no peak above threshold
    score: float | None = None  # robust z-score at the peak
    threshold: float


class ImpactSignals(BaseModel):
    visual: ImpactSignal
    audio: ImpactSignal | None  # None: audio cue unavailable (no ffmpeg / no audio track)


class ImpactCandidate(BaseModel):
    t: float  # onset of the jolt, seconds into the original video
    score: float  # robust z-score of the peak


class CropInfo(BaseModel):
    """The automatic excerpt around the crash (crop.mp4); times are seconds into the original video."""

    start_s: float
    end_s: float
    around_t: float


class RoadView(BaseModel):
    """The road camera's panel of an edited / broadcast video, in source pixels (Section 3)."""

    x: int = Field(ge=0)
    y: int = Field(ge=0)
    w: int = Field(ge=160)
    h: int = Field(ge=90)


class ImpactInfo(BaseModel):
    evidence_sha256: str
    auto_t: float | None
    signals: ImpactSignals
    confirmed_t: float | None = None
    candidates: list[ImpactCandidate] = Field(default_factory=list)  # strongest first; auto_t is the first
    crop: CropInfo | None = None
    road_view: RoadView | None = None  # analysis is cropped to this panel (None: the whole frame is the road camera)


class ImpactConfirm(BaseModel):
    t: float
    road_view: RoadView | None = None


class VideoInfo(BaseModel):
    evidence_sha256: str
    fps: float
    frame_count: int
    duration_s: float
    width: int
    height: int
    thumb_fps: float
    thumbs: list[str]


class VideoInfoWithImpact(VideoInfo):
    impact: ImpactInfo


class FrameEntry(BaseModel):
    i: int
    t: float  # seconds within the extracted clip
    src_t: float  # seconds within the original video
    file: str


class FramesManifest(BaseModel):
    evidence_sha256: str
    fps: int
    clip_start_s: float
    impact_t_clip: float
    source_fps: float
    frames: list[FrameEntry]
    dir: str = "frames"  # directory (inside the case dir) holding the files; versioned per extraction run


# ---------------------------------------------------------------- perception + reconstruction (Slices R2-R4)
VEHICLE_CLASSES = ("car", "motorcycle", "bus", "truck")


class DetObject(BaseModel):
    track: int  # ByteTrack id after cleanup; -1 = untracked (kept only for traffic lights)
    cls: str  # car | truck | bus | motorcycle | person | traffic_light | stop_sign
    bbox: tuple[float, float, float, float]  # x1, y1, x2, y2 in frame pixels
    conf: float
    state: SignalState | None = None  # traffic lights only, after the 5-frame vote


class DetFrame(BaseModel):
    i: int
    t: float
    objects: list[DetObject]


class TrackSummary(BaseModel):
    track: int
    cls: str
    first: int
    last: int
    n: int
    mean_conf: float


class Detections(BaseModel):
    evidence_sha256: str
    fps: int
    width: int
    height: int
    model: str
    frames: list[DetFrame]
    tracks: list[TrackSummary]  # vehicle tracks only, longest first
    hood_row: int | None = None  # first image row of the camera car's own hood/dashboard (None: none visible)


class OtherVehiclePick(BaseModel):
    frame: int = Field(ge=0)
    u: float
    v: float


class CalibrationRequest(BaseModel):
    """Four clicks on a road rectangle of known size: near-left, near-right, far-right, far-left
    (frame pixels), and which vehicle is B (a tap on one frame; None = pick automatically)."""

    points: list[tuple[float, float]] = Field(min_length=4, max_length=4)
    width_m: float = Field(ge=1.5, le=6.0)
    length_m: float = Field(ge=1.0, le=60.0)
    other: OtherVehiclePick | None = None
    frame: int = Field(default=0, ge=0)  # the frame the corners were placed on (used to snap them to the paint)
    # "dashes": length_m is a known distance along the lane (a dash cycle). "width_only": the lane has no dashes;
    # the distance between the near and far points is computed from the lane width and an assumed lens angle.
    mode: Literal["dashes", "width_only"] = "dashes"
    # The lens angle (horizontal, degrees). None: from the camera type chosen at upload (crashlens/lens.py).
    hfov_deg: float | None = Field(default=None, ge=20.0, le=170.0)
    # What the left line of the user's lane is: the centre line between opposing traffic enables the
    # left-of-centre fact (Tex. Transp. Code § 545.051); "unknown" leaves it out.
    left_line: Literal["lane", "centre", "unknown"] = "unknown"
    # Lanes in each direction, confirmed by the user (suggested from the lane paint, crashlens/pipeline/lanecount.py).
    # None: the road template's default (2 on a straight road, 1 elsewhere).
    lanes_per_dir: int | None = Field(default=None, ge=1, le=4)
    # Who placed the four corners: the user (default) or an automatic proposal. Picks the error model the fault rules'
    # margins use (crashlens/fault/error_model.py).
    corners_source: Literal["user", "auto"] = "user"
    # Per corner: the user kept a click that did not snap onto paint ("Keep my click"); it counts half a snapped corner
    # (crashlens/pipeline/reconstruct.py paint_score).
    confirmed: list[bool] | None = Field(default=None, min_length=4, max_length=4)
    # Opt-in: rescale distances so the camera car's speed matches the dashcam's burned-in speed overlay. The
    # overlay is then calibration, not validation (eval-overlay leaves such cases out).
    scale_from_overlay: bool = False
    # B's vehicle type (crashlens/vehicle_types.yaml): "user" = picked or confirmed on the tap screen (used as is);
    # "suggested" = left as the tap screen's suggestion (reconstruction re-suggests it from B's measured height).
    other_type: VehicleTypeId | None = None
    other_type_source: Literal["suggested", "user"] | None = None


class LanesRequest(BaseModel):
    """Correct the lanes per direction after the analysis (a user correction, recorded like a dispute)."""

    lanes_per_dir: int = Field(ge=1, le=4)


class LocationRequest(BaseModel):
    """Correct a case's location type after the analysis (a user correction, recorded like a dispute)."""

    location_type: LocationType


class VehicleTypesRequest(BaseModel):
    """Change a case's vehicle types after the analysis (None = keep). B's type becomes the user's."""

    vehicle_type: VehicleTypeId | None = None  # A, the camera vehicle
    other_type: VehicleTypeId | None = None  # B


class Calibration(CalibrationRequest):
    evidence_sha256: str
    homography: list[list[float]]  # 3x3, frame pixels -> road metres (rectangle frame)
    created_at: str


class ReconReport(BaseModel):
    """How much to trust the reconstruction; shown beside the replay."""

    evidence_sha256: str
    other_track: int
    other_cls: str
    focal_px: float
    focal_source: Literal["homography", "assumed"]
    camera_height_m: float | None
    ego_frames_ok: int
    ego_frames_total: int
    other_frames: int
    signal_source: Literal["detected", "none"]
    signals_inferred: list[str]  # signal ids whose state was inferred from the phase, not seen
    # clicked (user corners on paint) / auto (placed automatically) / low_confidence: picks the margins' error model.
    # None in reports from before it existed (the realistic model is used).
    calibration_source: Literal["clicked", "auto", "low_confidence"] | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    warnings: list[str]
    corners_snapped: int = 0  # calibration corners moved onto the lane paint (0-4)
    corners_kept: int = 0  # corners off detected paint that the user kept by hand (count half)
    # reconstructed own speed vs the dashcam's burned-in speed overlay (OCR), when the clip has one
    overlay_check: dict[str, Any] | None = None
    impact_gap_m: float | None = None  # footprint gap at the confirmed impact (> 2 m = reconstruction failure)
    # B's vehicle type: id, source ("user" | "suggested"), why, and the evidence a suggestion used (detector class,
    # median measured height in m, median box height/width, number of boxes)
    other_type: dict[str, Any] | None = None
    corners: list[dict[str, Any]] = Field(
        default_factory=list
    )  # per calibration corner: snapped onto paint, or why not
    lens_sensitivity: dict[str, Any] | None = None  # speed range over plausible lens angles (Section 2.6)
    samples: dict[str, Any] | None = None  # per vehicle, up to the impact: counts of measured / interpolated / assumed
    implausible: dict[str, Any] = Field(default_factory=dict)  # per vehicle: implausible samples (plausibility.py)
    scale_from_overlay: dict[str, Any] | None = None  # {"factor", "applied"} when the user opted in
