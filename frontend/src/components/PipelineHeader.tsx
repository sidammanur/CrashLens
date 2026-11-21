export function PipelineHeader({ caseId, sha }: { caseId?: string; sha?: string | null }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-2 border-b border-slate-800 pb-4">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-400">CrashLens</p>
        <h1 className="text-2xl font-semibold tracking-tight">
          {caseId ? <>Case <span className="font-mono">{caseId}</span></> : 'Reconstruct a crash from your dashcam video'}
        </h1>
      </div>
      {sha && (
        <dl className="text-xs text-slate-400">
          <div className="flex gap-2">
            <dt>Evidence SHA-256</dt>
            <dd className="break-all font-mono text-slate-300">{sha}</dd>
          </div>
        </dl>
      )}
    </header>
  )
}
