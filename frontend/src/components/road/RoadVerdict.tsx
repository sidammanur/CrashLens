import type { ReactNode } from 'react'
import { confidenceReason } from '../../lib/plain'
import { verdictSentence } from '../../lib/verdictSentence'
import type { Verdict } from '../../types'

/** The top of the results page: the verdict as one sentence with its range, the low-confidence reason if there is one,
 * and everything else about the split (the bar, speeds, recovery, the disclaimer) in one closed section. */
export function RoadVerdict({ verdict, details }: { verdict: Verdict; details: ReactNode }) {
  const v = verdictSentence(verdict.split, verdict.split_range, verdict.confidence_level)
  const raw = verdict.confidence_level === 'low' ? verdict.confidence_reasons?.[0] : null
  const reason = raw ? confidenceReason(raw) : null // the engine's reason, in plain words
  return (
    <section aria-label="Verdict" className="font-road text-road-ink">
      <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
        <h1 className="road-title text-[28px] lg:text-[32px]">{v.sentence}</h1>
        {v.range && <span className="road-value text-road-ink2">{v.range}</span>}
      </div>
      {reason && <p className="road-body mt-2 text-road-ink2">{reason}</p>}
      <details className="mt-4 border-t border-road-line pt-3">
        <summary className="road-focus road-label cursor-pointer text-road-ink2">Speeds and recovery</summary>
        <div className="mt-3 space-y-3">
          {details}
          <p className="road-small text-road-ink2">{verdict.disclaimer}</p>
        </div>
      </details>
    </section>
  )
}
