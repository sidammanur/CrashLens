import { formatReceived, locationLabel } from '../lib/format'
import type { CaseMeta } from '../types'

/** The case's title (where it happened, which vehicle is yours) and its evidence identity. */
export function CaseHeader({ meta }: { meta: CaseMeta }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-2 pt-8">
      <div>
        <h1 className="text-[24px] leading-8 lg:text-[32px] lg:leading-10">
          {locationLabel(meta.location_type)}
          {meta.sample && <span className="ml-3 rounded bg-slate-800 px-2 py-0.5 align-middle text-xs font-semibold text-slate-300">sample</span>}
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Case <span className="font-mono">{meta.case_id}</span> · you are Vehicle {meta.user_vehicle}
        </p>
      </div>
      <dl className="text-xs text-slate-500">
        <div className="flex gap-2"><dt>Evidence SHA-256</dt><dd className="break-all font-mono text-slate-300" title={meta.evidence_sha256}>{meta.evidence_sha256.slice(0, 16)}…</dd></div>
        <div className="flex gap-2"><dt>Received</dt><dd className="font-mono text-slate-300">{formatReceived(meta.received_at)}</dd></div>
      </dl>
    </header>
  )
}
