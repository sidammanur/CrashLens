// eslint-disable-next-line @typescript-eslint/no-unused-vars -- `sha` stays in the props for callers
export function PipelineHeader({ caseId, sha: _sha }: { caseId?: string; sha?: string | null }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-2 border-b border-slate-800 pb-4">
      <div>
        {!caseId && <p className="road-label text-slate-500">CrashLens</p>}
        <h1 className="h-page">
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
      {/* the evidence hash is in Technical details on the results page and in the export */}
    </header>
  )
}
