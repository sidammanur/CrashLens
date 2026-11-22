export function PipelineHeader({ caseId, sha }: { caseId?: string; sha?: string | null }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-2 border-b border-slate-800 pb-4">
      <div>
        {!caseId && <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-400">CrashLens</p>}
        <h1 className="text-2xl font-semibold tracking-tight">
          {caseId ? <>Case <span className="font-mono">{caseId}</span></> : 'Dashcam crash analysis under Texas traffic law'}
        </h1>
        {!caseId && (
          <p className="mt-2 max-w-2xl text-sm text-slate-400">
            Upload the clip, confirm the moment of impact, and mark one lane on the road. You get a 3D replay of both
            vehicles, the speeds, gaps and signal states measured from the video, and a fault split that cites the
            statute behind each point.
          </p>
        )}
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
