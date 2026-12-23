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
export const MAX_B_ERROR_M = 1.0

export interface SampleIndexEntry { slug: string; kind: string; error?: { b_rel_m: number; t: number } | null; run?: { click_noise_px: number; seed: number } }

/** Whether a sample goes on the site: real clips always (when cleared), rendered ones only if B is within 1 m. */
export function onSite(s: SampleIndexEntry): boolean {
  return s.kind !== 'synthetic' || (s.error != null && s.error.b_rel_m <= MAX_B_ERROR_M)
}

/** The sample's details line: how its lane corners were placed. */
export function cornersNote(s: SampleIndexEntry): string | null {
  if (!s.run) return null
  return s.run.click_noise_px === 0 ? 'Lane corners placed exactly' : `Lane corners placed with ±${s.run.click_noise_px} px of click error`
}
