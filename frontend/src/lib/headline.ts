import type { Split, SplitRange } from '../types'

/** The result's headline, from the engine's own status, split and confidence (docs/redesign/kit/MASTER_PROMPT.md):
 * one driver: "Mostly driver B" (normal) or "Probably driver B" (low); shared: "Both drivers, more on B" or
 * "Both drivers, evenly"; no split: "No verdict". `accent` is the part drawn in the accent color. */
export interface Headline { lead: string; accent: string; range: string | null; shared: boolean; none: boolean }

const p = (x: number) => Math.round(x * 100)

export function headline(split: Split | null, range: SplitRange | null, confidence: string | null | undefined): Headline {
  if (!split) return { lead: 'No verdict', accent: '', range: null, shared: false, none: true }
  if (split.A === split.B) return { lead: 'Both drivers, ', accent: 'evenly', range: null, shared: true, none: false }
  const who: 'A' | 'B' = split.B > split.A ? 'B' : 'A'
  const other = who === 'A' ? 'B' : 'A'
  const r = range?.[who] ?? null
  const rangeText = r ? `${p(r[0])}–${p(r[1])}%` : `${p(split[who])}%`
  if (split[other] > 0) return { lead: 'Both drivers, ', accent: `more on ${who}`, range: rangeText, shared: true, none: false }
  return { lead: confidence === 'low' ? 'Probably ' : 'Mostly ', accent: `driver ${who}`, range: rangeText, shared: false, none: false }
}

/** One line for lists (your clips, the samples): "B, 80–100%" or "No verdict". */
export function shortResult(split: Split | null, range: SplitRange | null): string {
  if (!split) return 'No verdict'
  if (split.A === split.B) return 'Both, evenly'
  const who: 'A' | 'B' = split.B > split.A ? 'B' : 'A'
  const r = range?.[who]
  return `${who}, ${r ? `${p(r[0])}–${p(r[1])}%` : `${p(split[who])}%`}`
}

const ENTRY_NOTES: Record<string, string> = { // backend/crashlens/samples.py _ENTRY_NOTES, same wording
  'already in the lane when first measured': "B already looked inside A's lane when first seen",
  "never fully inside the other car's lane": "B was never measured fully inside A's lane",
}

/** Why there's no verdict, in one line: the same reason samples.abstain_note gives, from the verdict's facts. */
export function noVerdictReason(facts: readonly { type: string; value: Record<string, unknown> }[]): string {
  for (const f of facts) {
    const note = f.type === 'lane_change' ? f.value.entry_note : null
    if (typeof note !== 'string') continue
    for (const [key, text] of Object.entries(ENTRY_NOTES)) if (note.startsWith(key)) return `${text}, so the cut-in couldn't be established.`
  }
  return 'No rule had enough measured evidence to apply.'
}
