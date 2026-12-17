import { plainText } from '../lib/plain'
import { btn } from '../lib/ui'
import type { Status } from '../types'
import { EvidencePanel } from './evidence/EvidencePanel'

/** Optional step between the calibration and the results: evidence added here (a police report, photos, a witness)
 * is read when the verdict is first worked out, so it shapes the first verdict. Shown while the analysis runs; it can
 * be skipped, and evidence can still be added on the results page. */
export function EvidenceStep({ caseId, status, onNext }: { caseId: string; status: Status | null; onNext: () => void }) {
  const done = status?.stage === 'done'
  const pct = Math.round(status?.percent ?? 0)
  return (
    <section aria-label="Add evidence" className="space-y-6 pt-4">
      <div className="max-w-2xl space-y-2">
        <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate-500">Optional</p>
        <h2 className="text-2xl font-semibold text-slate-100">Add evidence before the verdict</h2>
        <p className="text-slate-300">
          A police report, photos or a witness statement added now is part of the first verdict. The analysis keeps running
          meanwhile. You can skip this and add evidence later on the results page.
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-4">
        <p role="status" className="text-sm text-slate-400">
          {done ? 'The analysis is done.' : `Analysing: ${status?.message ? plainText(status.message) : 'starting'} · ${pct}%`}
        </p>
        <button type="button" className={btn(done ? 'primary' : 'secondary')} onClick={onNext}>
          {done ? 'See the results' : 'Skip this step'}
        </button>
      </div>
      <EvidencePanel caseId={caseId} onChanged={() => undefined} />
    </section>
  )
}
