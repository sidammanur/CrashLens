/** What the verdict's big numeral may say. A huge number must never imply more certainty than the verdict has: a single
 * percentage only with normal confidence and a narrow plausible range; otherwise the range, or (low confidence with no
 * range) "likely responsible". The footnote says why. Used by the results verdict and anywhere a split is shown large. */
import type { Split, SplitRange } from '../types'

export const WIDE_RANGE = 0.2 // a plausible range wider than 20 points is shown as the range, not one number

export interface VerdictDisplay {
  kind: 'single' | 'range' | 'likely' | 'none'
  lead: 'A' | 'B' | null
  big: string
  unit: string
  aria: string
  footnote: string
}

const p = (x: number) => Math.round(x * 100)

export function verdictDisplay(split: Split | null, range: SplitRange | null, lowReasons: readonly string[]): VerdictDisplay {
  if (!split) return { kind: 'none', lead: null, big: '–', unit: '', aria: 'Not enough evidence', footnote: 'No rule fired for either driver: no split, no guess.' }
  const even = split.A === split.B
  const lead: 'A' | 'B' = split.B > split.A ? 'B' : 'A'
  const r = range ? range[lead] : null
  const span = r ? `${p(r[0])}–${p(r[1])}` : null
  const low = lowReasons.length > 0
  const wide = !!r && r[1] - r[0] > WIDE_RANGE
  if (!low && !wide)
    return {
      kind: 'single', lead: even ? null : lead, big: String(p(split[lead])), unit: '%',
      aria: even ? 'Shared equally: 50% each' : `Driver ${lead}: ${p(split[lead])}% responsible`,
      footnote: `Normal confidence${span ? ` · plausible range ${span} %` : ''} · every fact moved by its own measurement error`,
    }
  if (low && !r)
    return { kind: 'likely', lead, big: 'likely responsible', unit: '', aria: `Driver ${lead}: likely responsible, low confidence`,
             footnote: `Low confidence: ${lowReasons[0]}` }
  return {
    kind: 'range', lead, big: span!, unit: '%',
    aria: `Driver ${lead}: ${p(r![0])} to ${p(r![1])}% responsible${low ? ', low confidence' : ''}`,
    footnote: low ? `Low confidence: ${lowReasons[0]}` : `Wide range: moving each fact by its own measurement error spans ${span} %`,
  }
}
