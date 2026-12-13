import type { SignalState, TrackSample } from '../types'

export interface Pose {
  x: number
  y: number
  heading: number
  speed: number
  sigma: number
}

const TAU = Math.PI * 2

/** Shortest signed angular difference b - a, in (-PI, PI]. */
export function angleDelta(a: number, b: number): number {
  let d = (b - a) % TAU
  if (d > Math.PI) d -= TAU
  else if (d <= -Math.PI) d += TAU
  return d
}

const lerp = (a: number, b: number, k: number) => a + (b - a) * k

/** Index of the last sample with s.t <= t (clamped to [0, n-1]). Samples are sorted by t. */
export function lowerIndex(track: readonly TrackSample[], t: number): number {
  let lo = 0
  let hi = track.length - 1
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1
    if (track[mid].t <= t) lo = mid
    else hi = mid - 1
  }
  return lo
}

/** Pose at time t: linear between the two surrounding samples, clamped outside the track. */
export function poseAt(track: readonly TrackSample[], t: number): Pose {
  if (track.length === 0) throw new Error('empty track')
  const first = track[0]
  const last = track[track.length - 1]
  if (t <= first.t) return { ...first }
  if (t >= last.t) return { ...last }
  const i = lowerIndex(track, t)
  const a = track[i]
  const b = track[i + 1]
  const k = (t - a.t) / (b.t - a.t)
  return {
    x: lerp(a.x, b.x, k),
    y: lerp(a.y, b.y, k),
    heading: a.heading + angleDelta(a.heading, b.heading) * k,
    speed: lerp(a.speed, b.speed, k),
    sigma: lerp(a.sigma, b.sigma, k),
  }
}

/** Signal states are step functions: the last phase starting at or before t. */
export function signalStateAt(states: readonly { t: number; s: SignalState }[], t: number): SignalState {
  let current: SignalState = states[0]?.s ?? 'unknown'
  for (const p of states) if (p.t <= t) current = p.s
  return current
}

/**
 * rotation.y that turns a model's local +z (the lamp face) toward an oncoming driver whose
 * heading is `approachHeading`. Local +z after yaw φ is scene (sin φ, −cos φ); we want it to
 * point opposite the driver's travel, (−cos θ, −sin θ), so φ = θ − π/2.
 */
export const signalYaw = (approachHeading: number): number => approachHeading - Math.PI / 2

/** Scene (x east, y north) to three.js (x, y up, z). */
export const toThree = (x: number, y: number, h = 0): [number, number, number] => [x, h, -y]

/** Seconds before contact at which the pre-impact speed is read (the contact frames themselves are jolted). */
export const PRE_IMPACT_LEAD_S = 0.3

/** A vehicle's speed (m/s) just before the impact: after contact the replay shows a modelled slide to rest. */
export function preImpactSpeed(track: readonly TrackSample[], impactT: number): number {
  return poseAt(track, Math.max(track[0]?.t ?? 0, impactT - PRE_IMPACT_LEAD_S)).speed
}

export type SampleKind = 'measured' | 'interpolated' | 'assumed' | 'unreliable'

/** Time the vehicle is first measured, or null when it is seen from the start (or the scene has no sample types). */
export function firstSeen(track: readonly TrackSample[]): number | null {
  if (!track.some((p) => p.kind)) return null
  const i = track.findIndex((p) => p.kind === 'measured')
  return i <= 0 ? null : track[i].t
}

/** Sample kind at time t (the sample at or before t); undefined in scenes without sample types. */
export function kindAt(track: readonly TrackSample[], t: number): SampleKind | undefined {
  if (track.length === 0) return undefined
  return track[lowerIndex(track, t)].kind ?? undefined
}

/** Consecutive runs of one kind. A run keeps the next run's first sample, so the drawn line has no gaps. */
export function kindRuns(track: readonly TrackSample[]): { kind: SampleKind; samples: TrackSample[] }[] {
  const runs: { kind: SampleKind; samples: TrackSample[] }[] = []
  for (const p of track) {
    const kind = (p.kind ?? 'measured') as SampleKind
    const last = runs[runs.length - 1]
    if (last && last.kind === kind) last.samples.push(p)
    else {
      if (last) last.samples.push(p)
      runs.push({ kind, samples: [p] })
    }
  }
  return runs
}

/** The speed shown as "just before impact": the last measured or short-gap sample at or before 0.3 s before contact,
 * within 1 s of it; null if there is none (the speed there is assumed, not measured). Scenes without sample types
 * keep the 0.3 s pose. */
export function preImpactReading(track: readonly TrackSample[], impactT: number):
  { speed: number; t: number; kind: SampleKind | null } | null {
  if (!track.some((p) => p.kind)) {
    const t = Math.max(track[0]?.t ?? 0, impactT - PRE_IMPACT_LEAD_S)
    return { speed: poseAt(track, t).speed, t, kind: null }
  }
  for (let i = track.length - 1; i >= 0; i--) {
    const p = track[i]
    if (p.t > impactT - PRE_IMPACT_LEAD_S + 1e-6) continue
    if (p.t < impactT - 1.0 - 1e-6) break
    if (p.kind === 'measured' || p.kind === 'interpolated') return { speed: p.speed, t: p.t, kind: p.kind }
  }
  return null
}
