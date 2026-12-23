import { formatReceived, locationLabel } from '../lib/format'
import type { CaseMeta } from '../types'

/** The case's title (where it happened, which vehicle is yours) and its evidence identity. */
export function CaseHeader({ meta }: { meta: CaseMeta }) {
  return (
    <header className="flex flex-wrap items-baseline justify-between gap-x-8 gap-y-1 pt-8 font-road text-road-ink2">
      {/* one line of context above the verdict, which is the page's heading */}
      <p className="road-small">
        <span className="road-label text-road-ink">{locationLabel(meta.location_type)}{meta.sample ? ' (sample)' : ''}</span>
        {' '}Case <span className="font-road-mono">{meta.case_id}</span>, you are driver {meta.user_vehicle}
      </p>
      <dl className="road-small flex flex-wrap gap-x-4">
        <div className="flex gap-2"><dt>Evidence SHA-256</dt><dd className="break-all font-road-mono" title={meta.evidence_sha256}>{meta.evidence_sha256.slice(0, 16)}…</dd></div>
        <div className="flex gap-2"><dt>Received</dt><dd className="font-road-mono">{formatReceived(meta.received_at)}</dd></div>
      </dl>
    </header>
  )
}
