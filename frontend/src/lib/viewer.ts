/** The sample viewer's data and small helpers (components/viewer/). Synthetic samples are static files written by
 * backend/scripts/sample_viewer.py into public/samples/; real samples are local-only cases listed by the API. */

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
  ready?: boolean // real samples: analysed, and the case's video is that clip
  reason?: string | null
}

export interface Frame { t: number; b: [number, number, number, number] | null; aMph: number | null; bMph: number | null }
export interface Readings { fps: number; frames: Frame[] }
export interface TruthOverlay { paths: { B: [number, number, number][] }; error: { b_rel_m: number; t: number } | null }

export const MODE_LABEL: Record<ViewerMode, string> = {
  footage: 'Footage', reconstruction: 'Reconstruction', compare: 'Compare', truth: 'Truth',
}

export function modesFor(kind: SampleKind): ViewerMode[] {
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

export const samplePath = (slug: string, file: string): string => `/samples/${slug}/${file}`
