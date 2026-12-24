/** The sample viewer's data and small helpers (components/viewer/). Synthetic samples are static files written by
 * backend/scripts/sample_viewer.py into public/samples/; real samples are local-only cases listed by the API. */

import type { Scene } from '../types'
import { asset } from './asset'

export type SampleKind = 'synthetic' | 'real'
export type ViewerMode = 'footage' | 'reconstruction' | 'compare' | 'truth'

export interface SampleInfo {
  slug: string
  kind: SampleKind
  title: string
  caption?: string
  case_id: string | null
  impact_t?: number
  duration_s?: number
  clip_offset_s?: number
  error?: { b_rel_m: number; t: number } | null
  run?: { click_noise_px: number; seed: number }
  ready?: boolean // local real samples (from the API): analysed, and the case's video is that clip
  reason?: string | null
  /** false: the video isn't shipped (public real-footage demos): reconstruction and measurements only */
  footage?: boolean
  /** why the verdict abstained, derived from its facts by the export (backend/crashlens/samples.py) */
  abstain_note?: string
  /** a real clip without a crash: measurements only, never a verdict */
  demo?: 'measurement'
  /** where the original lives, and who made it (Pexels) */
  credit?: { creator: string; creator_url: string; url: string }
}

export const MEASUREMENT_DEMO = 'Measurement demo: no crash. Shows speeds, lanes and vehicles CrashLens measures from real footage.'

export interface Frame { t: number; b: [number, number, number, number] | null; aMph: number | null; bMph: number | null }
export interface Readings { fps: number; frames: Frame[] }
export interface TruthOverlay { paths: { B: [number, number, number][] }; error: { b_rel_m: number; t: number } | null }

export const MODE_LABEL: Record<ViewerMode, string> = {
  footage: 'Footage', reconstruction: 'Reconstruction', compare: 'Compare', truth: 'Truth',
}

export function modesFor(kind: SampleKind, footage = true): ViewerMode[] {
  if (!footage) return ['reconstruction']
  return kind === 'synthetic' ? ['footage', 'reconstruction', 'compare', 'truth'] : ['footage', 'reconstruction', 'compare']
}

/** The analysed frame nearest to t (within half a frame at 10 fps), or null. */
export function readingAt(r: Readings | null, t: number): Frame | null {
  if (!r || r.frames.length === 0) return null
  let best = r.frames[0]
  for (const f of r.frames) if (Math.abs(f.t - t) < Math.abs(best.t - t)) best = f
  return Math.abs(best.t - t) <= 0.06 ? best : null
}

export const nearImpact = (t: number, impactT: number): boolean => Math.abs(t - impactT) <= 0.12

export const clampSplit = (pct: number): number => Math.min(95, Math.max(5, pct))

export const samplePath = (slug: string, file: string): string => asset(`/samples/${slug}/${file}`)

/** A vehicle's speed (mph) from the reconstruction at t: measured (or briefly interpolated) samples only, else null. */
export function speedFromScene(scene: Scene, id: 'A' | 'B', t: number): number | null {
  const tr = scene.vehicles.find((v) => v.id === id)?.track ?? []
  if (tr.length === 0) return null
  let best = tr[0]
  for (const p of tr) if (Math.abs(p.t - t) < Math.abs(best.t - t)) best = p
  if (Math.abs(best.t - t) > 0.06 || (best.kind && best.kind !== 'measured' && best.kind !== 'interpolated')) return null
  return Math.round(best.speed * 2.236936 * 10) / 10
}

/** Where the results viewer opens: the latest moment at least `lead` s before impact when both cars were measured or
 * filled in across a short gap (seen, not assumed), so the first frame shows both. Falls back to `lead` s before
 * impact. */
export function openingFrame(scene: Scene, lead = 0.5, step = 0.1): number {
  const seen = (id: string, t: number) => {
    const v = scene.vehicles.find((x) => x.id === id)
    if (!v || v.track.length === 0) return false
    const near = v.track.reduce((m, p) => (Math.abs(p.t - t) < Math.abs(m.t - t) ? p : m))
    return Math.abs(near.t - t) <= 0.1 && (!near.kind || near.kind === 'measured' || near.kind === 'interpolated')
  }
  for (let t = scene.impact.t - lead; t >= 0; t -= step) if (seen('A', t) && seen('B', t)) return Math.round(t * 100) / 100
  return Math.max(0, scene.impact.t - lead)
}
