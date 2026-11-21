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
}

export interface Vehicle {
  id: Actor
  type: 'car' | 'pickup' | 'suv' | 'bus' | 'truck' | 'motorcycle'
  size: [number, number] // length, width (m)
  color: string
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
}

// ---------------------------------------------------------------- facts
export interface Fact {
  id: string
  actor: Actor
  type: string
  t: number
  value: Record<string, unknown>
  confidence: number
  source: 'video' | 'user_claim' | 'dispute'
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
  sample: boolean
}

// ---------------------------------------------------------------- verdict (Slice 1)
export type EvidenceType = 'second_video' | 'photo' | 'witness' | 'user_word'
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
  narrative: string | null
  disclaimer: string
}

export interface DisputeResponse {
  dispute: DisputeRecord
  verdict: Verdict
}

// ---------------------------------------------------------------- real-video pipeline (Slice R1)
export type Stage =
  | 'uploaded' | 'analyzing' | 'awaiting_impact' | 'extracting' | 'awaiting_calibration'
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

export interface ImpactInfo {
  evidence_sha256: string
  auto_t: number | null
  signals: { visual: ImpactSignal; audio: ImpactSignal | null }
  confirmed_t: number | null
}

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
