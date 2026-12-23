import type { Fact, Scene, Verdict } from '../types'
import { verdictSentence } from './verdictSentence'

/** The one line under the landing's sample viewer: what happened, and what CrashLens concluded, from the sample's own
 * verdict (a sentence never more certain than the verdict), or its abstain note. */
export function sampleOutcome(title: string, verdict: Pick<Verdict, 'split' | 'split_range' | 'confidence_level'>, abstainNote?: string): string {
  if (abstainNote) return `${title}. No verdict: ${abstainNote.replace(/^Abstains:\s*/, '')}`
  const v = verdictSentence(verdict.split, verdict.split_range, verdict.confidence_level)
  return `${title}. ${v.sentence}${v.range ? ` (${v.range})` : ''}`
}

/** Signals whose state was worked out from another light rather than read: the ones facing a driver with an inferred light. */
export function inferredSignals(scene: Pick<Scene, 'signals'>, facts: Pick<Fact, 'type' | 'actor' | 'evidence'>[]): string[] {
  const drivers = new Set(facts.filter((f) => f.type === 'signal_state_at_entry' && f.evidence?.inferred === true).map((f) => f.actor))
  return scene.signals.filter((s) => drivers.has(s.faces as never)).map((s) => s.id)
}

/** The note under a viewer whose red light was worked out rather than read (the red-light sample): true because the
 * pipeline reads only the head over the camera car's road (reconstruct.signal_timeline) and works out B's by phase. */
export function inferredRedNote(scene: Pick<Scene, 'signals'>, inferred: readonly string[]): string | null {
  const red = scene.signals.some((s) => inferred.includes(s.id) && s.states.some((x) => x.s === 'red'))
  return red ? "The red lights in view face driver B. CrashLens reads only driver A's light and works out B's from it." : null
}

/** A sample whose car B ends up more than this far from where it really was is left off the site (Sid, 2026-12-23). */
export const MAX_B_ERROR_M = 1.5

export interface SampleIndexEntry {
  slug: string; kind: string; error?: { b_rel_m: number; t: number } | null; run?: { click_noise_px: number; seed: number }; impact_t?: number | string
}

/** Whether a sample goes on the public site: real clips always (when cleared), rendered ones only if B is within 1.5 m. */
export function onSite(s: SampleIndexEntry): boolean {
  return s.kind !== 'synthetic' || (s.error != null && s.error.b_rel_m <= MAX_B_ERROR_M)
}

/** How far car B is from where it really was, in feet, at the last measured moment before the impact. */
export function errorNote(s: SampleIndexEntry): string | null {
  if (!s.error) return null
  const ft = s.error.b_rel_m * 3.28084
  const before = s.impact_t != null ? Number(s.impact_t) - s.error.t : null
  return `Car B is ${ft < 10 ? ft.toFixed(1) : Math.round(ft)} ft from where it really was${before != null && before >= 0.05 ? `, ${before.toFixed(1)} s before the impact` : ''}`
}

/** The sample's details line: how its lane corners were placed. */
export function cornersNote(s: SampleIndexEntry): string | null {
  if (!s.run) return null
  return s.run.click_noise_px === 0 ? 'Lane corners placed exactly' : `Lane corners placed with ±${s.run.click_noise_px} px of click error`
}

/** Which way the red lights in a rendered sample's footage face (the renderer, blender/cl_scene.py place_signals:
 * heads for an approach a scene signal controls show that driver's light; every other head follows its road, with
 * the cross road opposite). When A and B are on the same road, the reds in view face the cross street; when B comes
 * from the cross street on red, they face B. Null when the scene has no lights or nothing in view is red. */
export function redLightsNote(scene: Pick<Scene, 'signals' | 'vehicles'>): string | null {
  const heading = (id: string) => scene.vehicles.find((v) => v.id === id)?.track[0]?.heading
  const axis = (h: number) => (Math.abs(Math.sin(h)) > Math.abs(Math.cos(h)) ? 'ns' : 'ew')
  const light = (id: 'A' | 'B') => scene.signals.find((s) => s.faces === id)
  const red = (id: 'A' | 'B') => light(id)?.states.some((x) => x.s === 'red') ?? false
  const hA = heading('A'), hB = heading('B')
  if (!light('A') || hA === undefined || hB === undefined) return null
  if (axis(hA) === axis(hB) && !red('A') && !red('B'))
    return 'The red lights in view face the cross street, not either driver. Both drivers had green.'
  if (axis(hA) !== axis(hB) && red('B') && !red('A'))
    return "The red lights in view face driver B. CrashLens reads only A's light and works out B's from it."
  return null
}
