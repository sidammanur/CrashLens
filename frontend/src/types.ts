// Locked data contracts. Mirrors backend/crashlens/schemas.py — change both together.

export type Actor = 'A' | 'B'
export type SignalState = 'red' | 'yellow' | 'green' | 'green_arrow' | 'unknown'

// ---------------------------------------------------------------- scene.json
export interface TrackSample {
  t: number
  x: number
  y: number
  heading: number // radians, atan2(vy, vx)
  speed: number // m/s
  sigma: number // 1-sigma position uncertainty, m
  // measured (a detection), interpolated (gap <= 0.3 s) or assumed (outside the measured span, a longer gap, the
  // post-impact model); absent in scenes written before sample types existed
  kind?: 'measured' | 'interpolated' | 'assumed' | 'unreliable' | null // unreliable: physically implausible, never used
}

/** A vehicle type id from backend/crashlens/vehicle_types.yaml (GET /vehicle-types), or a legacy id
 * ('car', 'truck', 'suv_pickup', 'semi') in scenes saved before the type list existed. */
export type VehicleTypeId = string

export interface VehicleTypeInfo {
  id: VehicleTypeId
  label: string
  length_m: number
  width_m: number
  height_m: number
  articulated: boolean // how it's drawn: src/config/vehicleModels.ts
}

export interface Vehicle {
  id: Actor
  type: VehicleTypeId
  size: [number, number] // length, width (m)
  color: string
  track: TrackSample[]
  /** the body colour sampled from the video (#rrggbb); null when uncertain or never in view (the camera car) */
  paint?: string | null
}

/** Presentation only (3D replay): another tracked road user, where it was seen. Facts never use it. */
export interface OtherRoadUser {
  track_id: number
  cls: string
  type: string // a vehicle type id, or "pedestrian"
  size: [number, number]
  paint?: string | null
  track: TrackSample[]
}

export interface Signal {
  id: string
  pos: [number, number]
  faces: Actor
  states: { t: number; s: SignalState }[]
}

export interface Road {
  template:
    | 'straight_multilane'
    | 'intersection_signal_4way'
    | 'intersection_stop_4way'
    | 't_junction'
    | 'parking_aisle'
  lanes_per_dir: number
  centre_line_x?: number | null // user-confirmed centre line (scene x)
  lane_width_m: number
  stop_line_offset_m: number
}

export interface Impact {
  t: number
  pos: [number, number]
  type: 'rear_end' | 'sideswipe' | 'angle' | 'head_on'
  closing_speed: number
  contact: Partial<Record<Actor, string>>
}

export interface Scene {
  case_id: string
  evidence_sha256: string
  fps: number
  duration_s: number
  clip_offset_s: number
  road: Road
  signals: Signal[]
  vehicles: Vehicle[]
  impact: Impact
  others?: OtherRoadUser[] // presentation only (3D replay)
}

// ---------------------------------------------------------------- facts
export interface Fact {
  id: string
  actor: Actor
  type: string
  t: number
  value: Record<string, unknown>
  confidence: number
  source: 'video' | 'user_claim' | 'dispute' | 'police_report' | 'photo' | 'witness'
  evidence: { frames?: number[]; [k: string]: unknown }
  status: 'measured' | 'contested' | 'corrected'
  alternative: Record<string, unknown> | null
}

// ---------------------------------------------------------------- case
export interface CaseMeta {
  case_id: string
  evidence_sha256: string
  received_at: string
  location_type: 'intersection_signal' | 'intersection_stop' | 'multilane_road' | 'parking_lot'
  user_vehicle: Actor
  description: string
  posted_limit_mph: number | null
  weather: string | null
  surface: 'dry' | 'wet' | null
  vehicle_type?: VehicleTypeId // the camera vehicle (A): its size and camera-height prior
  sample: boolean
}

// ---------------------------------------------------------------- verdict (Slice 1)
export type EvidenceType = 'second_video' | 'photo' | 'witness' | 'user_word' | 'police_report'
export type DisputeOutcome = 'flipped' | 'contested'

export interface Split {
  A: number
  B: number
}

export interface SplitRange {
  A: [number, number]
  B: [number, number]
}

export interface FiredRule {
  rule_id: string
  title: string
  statute: string
  statute_url: string
  charges: Actor
  primary: boolean
  weight: number
  confidence: number
  causation: number
  contribution: number
  explanation: string
  fact_ids: string[]
  basis?: 'video' | 'evidence' // evidence: rests on a police report, photo or witness, not the video
  basis_note?: string | null
}

export interface Recovery {
  user_vehicle: Actor
  fault_pct: number
  barred: boolean
  recoverable_pct: number
  explanation: string
  statute: string
  statute_url: string
}

export interface DisputeRecord {
  id: number
  fact_id: string
  actor: Actor
  old_value: Record<string, unknown>
  new_value: Record<string, unknown>
  evidence_type: EvidenceType
  evidence_confidence: number
  outcome: DisputeOutcome
  old_split: number | null // Fault_A before / after
  new_split: number | null
  note: string | null
  created_at: string
}

export interface DisputeRequest {
  fact_id: string
  new_value: Record<string, unknown>
  evidence_type: EvidenceType
  note?: string
  evidence_sha256?: string
}

/** One rule for one driver: fired or not, and exactly why (Section 4.1). */
export interface RuleDiagnostic {
  rule_id: string
  title: string
  driver: Actor
  fired: boolean
  confidence?: number
  contribution?: number
  reasons: string[]
}

export interface Verdict {
  case_id: string
  evidence_sha256: string
  status: 'ok' | 'insufficient_evidence'
  user_vehicle: Actor
  split: Split | null
  split_range: SplitRange | null
  scores: Split
  fired_rules: FiredRule[]
  facts: Fact[] // effective facts (disputes applied)
  recovery: Recovery | null
  disputes: DisputeRecord[]
  diagnostics?: RuleDiagnostic[]
  confidence_level?: 'normal' | 'low'
  confidence_reasons?: string[]
  narrative: string | null
  conflicts?: EvidenceConflict[]
  corroborations?: EvidenceAgreement[]
  video_only?: { status: string; split: Split | null; confidence_level: string } | null
  disclaimer: string
}

/** Outside evidence that agrees with the video. */
export interface EvidenceAgreement {
  fact_type: string
  driver: Actor
  evidence_id: string
  source: 'police_report' | 'photo' | 'witness'
  rule_id?: string
  fact_id?: string
}

/** Outside evidence that disagrees with the video: both values; the video's stays unless disputed. */
export interface EvidenceConflict extends EvidenceAgreement {
  evidence_value: string
  video_value: string
  video_fact?: string
  hint?: string
}

// ---------------------------------------------------------------- external evidence (stays on this machine)
export type EvidenceKind = 'police_report' | 'photo' | 'witness' | 'video' | 'other'

export interface EvidenceItem {
  id: string
  kind: EvidenceKind
  filename: string | null
  note: string | null
  text: string | null
  mime: string | null
  size: number
  sha256: string
  received_at: string
  preview: 'original' | 'display.jpg' | null
  exif: { taken_at: string | null; gps: boolean; fields: number } | null
  annotation: Record<string, unknown> | null
  status_note: string | null
  time_check: { status: 'ok' | 'mismatch' | 'no_exif_time' | 'no_crash_time'; hours_from_crash?: number; crash_time_source?: string } | null
}

export interface EvidenceList {
  crash_time: { value: string; source: 'police_report' | 'user' } | null
  items: EvidenceItem[]
}

export interface Cr3Codes {
  factors: Record<string, string>
  weather: Record<string, string>
  light: Record<string, string>
  surface: Record<string, string>
  factor_rule: Record<string, string>
  source: string
}

export interface PoliceUnit {
  unit: number
  vehicle: Actor | null
  contributing: number[]
  may_have_contributed: number[]
  veh_year?: string | null
  veh_make?: string | null
  veh_model?: string | null
  veh_color?: string | null
  plate?: string | null
  driver_name?: string | null
  driver_dob?: string | null
  driver_address?: string | null
  driver_license?: string | null
}

export interface PoliceReport {
  units: PoliceUnit[]
  charges: { unit: number; charge: string; citation_number?: string | null }[]
  narrative: string
  diagram: string
  weather: number | null
  light: number | null
  surface: number | null
  crash_time: string | null
  investigator?: string | null
}

export interface PrefillResult {
  text_source: 'pdf_text_layer' | 'ocr' | 'none'
  text: string
  draft: PoliceReport
  fields: { path: string; value: unknown; snippet: string; confirmed: boolean }[]
  note: string
}

export interface DisputeResponse {
  dispute: DisputeRecord
  verdict: Verdict
}

// ---------------------------------------------------------------- real-video pipeline (Slice R1)
export type Stage =
  | 'uploaded' | 'queued' | 'analyzing' | 'awaiting_impact' | 'extracting' | 'awaiting_calibration'
  | 'detecting' | 'tracking' | 'reconstructing' | 'judging' | 'done' | 'failed'

export interface Status {
  stage: Stage
  percent: number // 0-100 within the current stage
  message: string
  updated_at: string
}

export interface UploadResponse {
  case_id: string
  evidence_sha256: string
  received_at: string
}

export interface ImpactSignal {
  t: number | null
  score: number | null
  threshold: number
}

export interface ImpactCandidate {
  t: number // jolt onset, seconds into the original video
  score: number
}

/** Automatic excerpt around the crash for long footage (crop.mp4); times are seconds into the original video. */
export interface CropInfo {
  start_s: number
  end_s: number
  around_t: number
}

export interface ImpactInfo {
  evidence_sha256: string
  auto_t: number | null
  signals: { visual: ImpactSignal; audio: ImpactSignal | null }
  confirmed_t: number | null
  candidates?: ImpactCandidate[] // strongest first
  crop?: CropInfo | null
  road_view?: RoadView | null
}

/** The road camera's panel of an edited / broadcast video, in source pixels. */
export interface RoadView { x: number; y: number; w: number; h: number }

export interface Layout {
  evidence_sha256: string
  kind: 'single_view' | 'letterbox' | 'multi_view'
  panels: { x: number; y: number; w: number; h: number; sharpness: number; blurred: boolean }[]
  suggested_crop: RoadView | null
  reason: string
}

/** A detected vehicle that may be the other party, ranked by approach (GET /cases/{id}/candidates). */
export interface Candidate {
  track: number
  cls: string
  plausible: boolean
  score: number
  closing_per_s: number
  time_to_contact_s: number | null
  nearness: number
  converging_per_s: number
  last_frame: number
  bbox: [number, number, number, number]
}

export interface CornerStatus { corner: string; snapped: boolean; kept?: boolean; reason: string | null; contrast: number | null; at: [number, number] }
export interface LaneSuggestion { suggested: number; certain: boolean; reason: string }
export interface CalibrationCheck { corners: CornerStatus[]; problems: string[]; lanes?: LaneSuggestion }

export interface Candidates { impact_frame: number; candidates: Candidate[]; plausible: number[]; tap_required: boolean }

export interface VideoInfo {
  evidence_sha256: string
  fps: number
  frame_count: number
  duration_s: number
  width: number
  height: number
  thumb_fps: number
  thumbs: string[]
  impact: ImpactInfo
}

export interface FrameEntry {
  i: number
  t: number
  src_t: number
  file: string
}

export interface FramesManifest {
  evidence_sha256: string
  fps: number
  clip_start_s: number
  impact_t_clip: number
  source_fps: number
  frames: FrameEntry[]
  dir: string // versioned directory holding the files
}

// ---------------------------------------------------------------- perception + reconstruction (Slices R2-R4)
export interface DetObject {
  track: number // -1 = untracked (traffic lights only)
  cls: string // car | truck | bus | motorcycle | person | traffic_light | stop_sign
  bbox: [number, number, number, number] // x1, y1, x2, y2 frame pixels
  conf: number
  state: SignalState | null
}

export interface DetFrame {
  i: number
  t: number
  objects: DetObject[]
}

export interface TrackSummary {
  track: number
  cls: string
  first: number
  last: number
  n: number
  mean_conf: number
}

export interface Detections {
  evidence_sha256: string
  fps: number
  width: number
  height: number
  model: string
  frames: DetFrame[]
  tracks: TrackSummary[]
  hood_row?: number | null // first image row of the camera car's hood (not road)
}

export interface OtherVehiclePick {
  frame: number
  u: number
  v: number
}

export interface CalibrationRequest {
  /** near-left, near-right, far-right, far-left (frame pixels) */
  points: [number, number][]
  width_m: number
  length_m: number
  other: OtherVehiclePick | null
  frame?: number // the frame the corners were placed on
  mode?: 'dashes' | 'width_only'
  hfov_deg?: number | null
  left_line?: 'lane' | 'centre' | 'unknown' // what the left line of the user's lane is
  lanes_per_dir?: number | null // lanes in the user's direction, confirmed by the user (suggested from the paint)
  scale_from_overlay?: boolean // opt-in: distances rescaled from the dashcam's speed overlay
  confirmed?: boolean[] // per corner: the user kept a click that did not snap onto paint
  other_type?: VehicleTypeId | null // B's vehicle type
  other_type_source?: 'suggested' | 'user' | null // left as suggested, or picked/confirmed by the user
}

/** A verdict in brief (vehicle-type change before/after). */
export interface VerdictSummary {
  status: string
  split: { A: number; B: number } | null
  split_range: unknown
  confidence_level: string
  fired: string[]
}

/** GET /cases/{id}/type-change */
export interface TypeChange {
  at: string
  stage: string | null
  changed: { A: [string | null, string | null]; B: [string | null, string | null] }
  before: VerdictSummary | null
  after: VerdictSummary | null
}

/** GET /cases/{id}/other-type: B's suggested type for a tap. */
export interface OtherTypeSuggestion {
  track: number
  type: VehicleTypeId
  why: string
  cls: string
  aspect: number | null
  boxes: number
}

export interface Calibration extends CalibrationRequest {
  evidence_sha256: string
  homography: number[][]
  created_at: string
}

export interface ReconReport {
  evidence_sha256: string
  other_track: number
  other_cls: string
  focal_px: number
  focal_source: 'homography' | 'assumed'
  camera_height_m: number | null
  ego_frames_ok: number
  ego_frames_total: number
  other_frames: number
  signal_source: 'detected' | 'none'
  signals_inferred: string[]
  confidence: number
  warnings: string[]
  corners_snapped?: number
  overlay_check?: {
    overlay_mph_median: number
    reconstructed_mph_median: number
    readings: number
    disagreement: number | null
    flagged: boolean
    max_disagreement: number
    // the same comparison over the last 2 s before the impact, the window the facts use (T-04)
    near_impact?: { overlay_mph_median: number; reconstructed_mph_median: number; readings: number; disagreement: number | null } | null
    used_for_calibration?: boolean
    compared?: false // set when too little own speed was measured to compare (then only flagged/readings/reason)
    reason?: string
  } | null
  impact_gap_m?: number | null // footprint gap at the confirmed impact; > 2 m = reconstruction failure
  other_type?: { id: VehicleTypeId; source: 'suggested' | 'user'; why: string; cls: string; height_m: number | null;
    aspect: number | null; boxes: number } | null
  corners?: CornerStatus[] // per calibration corner: snapped onto paint, or why not
  lens_sensitivity?: { depends_on_lens: boolean; speed_mph_range: [number, number] | null; penalty: number; text: string } | null
  scale_from_overlay?: { factor: number | null; applied: boolean } | null
}

export interface LightReadings {
  evidence_sha256: string
  fps: number
  states: SignalState[]
}

export interface RenderInfo {
  state: 'none' | 'rendering' | 'done' | 'failed'
  percent: number
  message: string
  view: 'chase' | 'aerial' | null
  updated_at: string | null
  available?: boolean
}
