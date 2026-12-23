import { lazy, Suspense, useState } from 'react'
import type { Status } from '../types'

const EvidencePanel = lazy(() => import('./evidence/EvidencePanel').then((m) => ({ default: m.EvidencePanel })))

const LABEL: Partial<Record<Status['stage'], string>> = {
  uploaded: 'Got it',
  queued: 'Waiting for the clip ahead to finish',
  analyzing: 'Reading the clip',
  extracting: 'Cutting out the seconds around the crash',
  detecting: 'Finding the cars',
  reconstructing: 'Measuring the road',
  judging: 'Checking the law',
}

/** The reconstruction stage reports its steps in its message: show the matching step name. */
/** One short line for what's happening now, from the backend's stage and message. */
function stepLabel(status: Status): string {
  const msg = status.message ?? ''
  if (status.stage === 'detecting') return /following/i.test(msg) ? 'Following them' : 'Finding the cars'
  if (status.stage === 'tracking') return 'Following them'
  if (status.stage === 'reconstructing') return /speeds/i.test(msg) ? 'Working out speeds' : 'Measuring the road'
  if (status.stage === 'judging') return 'Checking the law'
  return LABEL[status.stage] ?? 'Working'
}

/** While it works: the step bar's car moves with the real percentage; one line says what's happening, and evidence can
 * be added while you wait (never in the way). */
export function ProcessingScreen({ status, caseId }: { status: Status | null; caseId?: string }) {
  const pct = Math.round(status?.percent ?? 0)
  const label = status ? stepLabel(status) : 'Connecting'
  const [adding, setAdding] = useState(false)
  return (
    <section aria-label="Working" className="max-w-2xl space-y-4 pt-2">
      <p className="font-serif text-[36px] font-normal leading-tight tracking-[-0.02em] text-ink" role="status">{label}</p>
      {status?.stage === 'queued' && status.message && <p className="text-[15px] text-ink2">{status.message}</p>}
      <div role="progressbar" aria-label="Progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} className="font-mono text-[15px] text-ink2">{pct}%</div>
      {caseId && !adding && (
        <button type="button" onClick={() => setAdding(true)} className="min-h-[44px] text-left text-[15px] text-ink2 underline underline-offset-4 hover:text-white">
          Got a police report or photos? Add them while you wait.
        </button>
      )}
      {caseId && adding && <Suspense fallback={null}><EvidencePanel caseId={caseId} onChanged={() => undefined} /></Suspense>}
    </section>
  )
}
