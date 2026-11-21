import { formatReceived, humanize } from '../lib/format'
import type { CaseMeta } from '../types'

export function CaseHeader({ meta }: { meta: CaseMeta }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-2 border-b border-slate-800 pb-4">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-400">CrashLens</p>
        <h1 className="text-2xl font-semibold tracking-tight">
          Case <span className="font-mono">{meta.case_id}</span>
          {meta.sample && <span className="ml-3 rounded-sm bg-slate-800 px-2 py-0.5 align-middle text-xs font-medium text-slate-300">sample</span>}
        </h1>
        <p className="text-sm text-slate-400">{humanize(meta.location_type)} · you are Vehicle {meta.user_vehicle}</p>
      </div>
      <dl className="text-xs text-slate-400">
        <div className="flex gap-2"><dt>Evidence SHA-256</dt><dd className="break-all font-mono text-slate-300">{meta.evidence_sha256}</dd></div>
        <div className="flex gap-2"><dt>Received</dt><dd className="font-mono text-slate-300">{formatReceived(meta.received_at)}</dd></div>
      </dl>
    </header>
  )
}
