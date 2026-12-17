/** Presentation decisions for the 3D replay, kept out of the three.js components so they can be tested. */
import type { SignalState, TrackSample } from '../types'
import { lowerIndex } from './track'

/** Paint for a vehicle whose colour couldn't be read reliably (or the camera car, never in its own video). */
export const NEUTRAL_PAINT = '#b9bfc6'

export function paintColor(paint: string | null | undefined): string {
  return paint && /^#[0-9a-f]{6}$/i.test(paint) ? paint : NEUTRAL_PAINT
}

/** Wheel rotation (radians) at time t: distance travelled along the track so far over the wheel radius. A function of
 * t alone, so scrubbing, playing and jumping all show the same wheel. */
export function wheelAngle(track: readonly TrackSample[], t: number, radius: number): number {
  if (track.length < 2 || radius <= 0 || t <= track[0].t) return 0
  let d = 0
  for (let i = 1; i < track.length; i++) {
    const a = track[i - 1]
    const b = track[i]
    const seg = Math.hypot(b.x - a.x, b.y - a.y)
    if (b.t >= t) {
      d += seg * ((t - a.t) / Math.max(1e-9, b.t - a.t))
      return d / radius
    }
    d += seg
  }
  return d / radius
}

const HEADING_WINDOW_S = 0.25

/** Heading at t averaged over +-0.25 s (circular, triangle-weighted): frame-to-frame jitter out, real turns kept. */
export function smoothedHeading(track: readonly TrackSample[], t: number): number {
  if (track.length === 0) return 0
  let sx = 0
  let sy = 0
  const i0 = lowerIndex(track, t - HEADING_WINDOW_S)
  for (let i = i0; i < track.length && track[i].t <= t + HEADING_WINDOW_S; i++) {
    const w = 1 - Math.abs(track[i].t - t) / (HEADING_WINDOW_S + 1e-9)
    if (w <= 0) continue
    sx += w * Math.cos(track[i].heading)
    sy += w * Math.sin(track[i].heading)
  }
  if (sx === 0 && sy === 0) return track[lowerIndex(track, t)].heading
  const mean = Math.atan2(sy, sx)
  // keep it continuous with the raw heading (no 2*pi jumps against the unwrapped track)
  const raw = track[lowerIndex(track, t)].heading
  return mean + 2 * Math.PI * Math.round((raw - mean) / (2 * Math.PI))
}

/** Brake lights: on from the measured braking onset (a braking_onset fact) until the impact; off without one. */
export function brakeLightsOn(onsetT: number | undefined, impactT: number, t: number): boolean {
  return onsetT !== undefined && t >= onsetT && t < impactT
}

const OTHER_BASE = 0.8
const BRIEF_S = 1.0
const FAR_M = 50

/** Opacity of another road user (not A or B): neutral and slightly faded; fainter when tracked only briefly or far
 * from the camera car; hidden outside the time it was seen. */
export function otherOpacity(track: readonly TrackSample[], t: number, distanceM: number): number {
  if (track.length === 0) return 0
  const t0 = track[0].t
  const t1 = track[track.length - 1].t
  if (t < t0 - 0.05 || t > t1 + 0.05) return 0
  let o = OTHER_BASE
  const seen = t1 - t0
  if (seen < BRIEF_S) o *= 0.5 + 0.5 * (seen / BRIEF_S)
  if (distanceM > FAR_M) o *= Math.max(0.3, 1 - (distanceM - FAR_M) / 80)
  return o
}

export type LensName = 'lens_red' | 'lens_yellow' | 'lens_green' | 'lens_arrow'

const LIT: Partial<Record<SignalState, LensName>> = {
  red: 'lens_red', yellow: 'lens_yellow', green: 'lens_green', green_arrow: 'lens_arrow',
}

/** Which lens of a signal head glows for a state (none when the state wasn't seen). */
export function lensLit(state: SignalState, lens: LensName): boolean {
  return LIT[state] === lens
}
