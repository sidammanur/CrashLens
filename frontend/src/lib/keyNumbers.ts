import { PRE_IMPACT_LEAD_S } from './track'
import type { Scene, Verdict } from '../types'

/** The four numbers under the result (docs/redesign/kit/mockup/local-result.html), each with its error or how it was
 * got: the gap and distance when a turn was too close, then both drivers' speeds at the moment the rule is about, then
 * the closing speed. Read from the engine's facts and the scene's tracks; an assumed speed says so. */
export interface KeyNumber { value: string; label: string; sub: string }

const FT = 3.28084
const MPH = 2.236936
const num = (x: unknown): number | null => (typeof x === 'number' && Number.isFinite(x) ? x : null)

/** When the result is about: the primary rule's gap fact, else its first fact, else just before the crash. */
export function resultMoment(verdict: Pick<Verdict, 'fired_rules' | 'facts'>, scene: Pick<Scene, 'impact'>): { t: number; factId: string | null } {
  const rule = verdict.fired_rules.find((r) => r.primary) ?? verdict.fired_rules[0]
  const facts = rule ? verdict.facts.filter((f) => rule.fact_ids.includes(f.id)) : []
  const f = facts.find((x) => x.type === 'oncoming_ttc_s') ?? facts[0]
  return f ? { t: f.t, factId: f.id } : { t: scene.impact.t - PRE_IMPACT_LEAD_S, factId: null }
}

export function keyNumbers(verdict: Pick<Verdict, 'fired_rules' | 'facts'>, scene: Pick<Scene, 'impact' | 'vehicles'>): KeyNumber[] {
  const out: KeyNumber[] = []
  const { t, factId } = resultMoment(verdict, scene)
  const gap = verdict.facts.find((f) => f.type === 'oncoming_ttc_s' && (factId === null || f.id === factId)) ?? null
  let when = factId ? `at ${t.toFixed(1)} s` : 'just before the crash'
  if (gap) {
    const ttc = num(gap.value.ttc_s), sd = num(gap.value.ttc_s_sigma), d = num(gap.value.distance_m)
    const other = typeof gap.value.other === 'string' ? gap.value.other : gap.actor === 'A' ? 'B' : 'A'
    when = `as ${gap.actor} turned`
    if (ttc !== null) out.push({ value: `${ttc.toFixed(2)} s`, label: `Gap when ${gap.actor} turned`, sub: sd !== null ? `give or take ${sd.toFixed(2)}` : 'measured' })
    if (d !== null) out.push({ value: `${Math.round(d * FT)} ft`, label: `How far off ${other} was`, sub: 'at that moment' })
  }
  for (const v of scene.vehicles) {
    if (!v.track.length) continue
    const p = v.track.reduce((a, b) => (Math.abs(b.t - t) < Math.abs(a.t - t) ? b : a))
    out.push({ value: `${Math.round(p.speed * MPH)} mph`, label: `Driver ${v.id}`, sub: p.kind === 'assumed' ? 'assumed, not measured' : when })
  }
  const closing = num((scene.impact as { closing_speed?: unknown }).closing_speed)
  if (out.length < 4 && closing !== null) out.push({ value: `${Math.round(closing * MPH)} mph`, label: 'Closing speed', sub: 'at impact' })
  return out.slice(0, 4)
}
