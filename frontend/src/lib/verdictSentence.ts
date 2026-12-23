/** The verdict as one plain sentence, with the plausible range beside it. It follows verdictDisplay's rule: a single
 * share only at normal confidence with a narrow range; otherwise words ("mostly", "probably") and the range. */
import type { Split, SplitRange } from '../types'
import { WIDE_RANGE } from './verdictDisplay'

const p = (x: number) => Math.round(x * 100)

export function verdictSentence(split: Split | null, range: SplitRange | null, confidence: string | null | undefined):
  { sentence: string; range: string | null } {
  if (!split) return { sentence: 'No verdict. The evidence isn’t strong enough to decide.', range: null }
  if (split.A === split.B) return { sentence: 'Both drivers share the fault equally.', range: null }
  const lead: 'A' | 'B' = split.B > split.A ? 'B' : 'A'
  const r = range?.[lead] ?? null
  const rangeText = r ? `${lead} ${p(r[0])}–${p(r[1])} %` : null
  const low = confidence === 'low'
  if (!low && r && r[1] - r[0] <= WIDE_RANGE) return { sentence: `Driver ${lead} is ${p(split[lead])} % at fault.`, range: rangeText }
  const sentence = low ? `Driver ${lead} is probably mostly at fault. Low confidence.` : `Driver ${lead} is mostly at fault.`
  return { sentence, range: rangeText }
}
