import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import { AwaitingCalibrationScreen } from './components/AwaitingCalibrationScreen'
import { ConfirmImpactScreen } from './components/ConfirmImpactScreen'
import { FailedPanel } from './components/FailedPanel'
import { PipelineHeader } from './components/PipelineHeader'
import { ProcessingScreen } from './components/ProcessingScreen'
import { ResultsScreen } from './components/ResultsScreen'
import { UploadScreen } from './components/UploadScreen'
import { caseIdFromUrl, pushCase, pushHome } from './lib/route'
import { useStatus } from './lib/useStatus'
import type { Status } from './types'

function CaseRouter({ caseId, onHome }: { caseId: string; onHome: () => void }) {
  const { status, missing, error, apply } = useStatus(caseId)
  const [sha, setSha] = useState<string | null>(null)
  const [adjusting, setAdjusting] = useState(false)
  const [hasAnalysis, setHasAnalysis] = useState<boolean | null>(null)
  const [retryError, setRetryError] = useState<string | null>(null)
  const failed = status?.stage === 'failed'

  // A failed case with video analysis on disk can re-pick the impact; otherwise analysis must be redone.
  useEffect(() => {
    if (!failed) return
    let alive = true
    api.getVideoInfo(caseId).then(() => alive && setHasAnalysis(true)).catch(() => alive && setHasAnalysis(false))
    return () => { alive = false }
  }, [caseId, failed])

  useEffect(() => {
    let alive = true
    setSha(null)
    api.getCase(caseId).then((m) => alive && setSha(m.evidence_sha256)).catch(() => undefined)
    return () => { alive = false }
  }, [caseId])

  // Cases without a pipeline status are bundled results-only cases (it has its own header).
  if (missing) return <ResultsScreen caseId={caseId} />
  if (status?.stage === 'done') return <ResultsScreen caseId={caseId} />

  const confirmed = (s: Status) => { setAdjusting(false); apply(s) }
  const reingest = () => {
    setRetryError(null)
    api.reingest(caseId).then(apply).catch((e: unknown) => setRetryError(e instanceof Error ? e.message : String(e)))
  }
  let body
  if (error) body = <p role="alert" className="text-red-300">Lost contact with the API: {error}</p>
  else if (status?.stage === 'failed' && !adjusting)
    body = (
      <FailedPanel
        message={status.message} onHome={onHome} retryError={retryError}
        retry={hasAnalysis === null ? null : hasAnalysis ? 'impact' : 'reingest'}
        onRetry={hasAnalysis ? () => setAdjusting(true) : reingest}
      />
    )
  else if (status?.stage === 'awaiting_impact' || ((status?.stage === 'awaiting_calibration' || failed) && adjusting))
    body = <ConfirmImpactScreen caseId={caseId} onConfirmed={confirmed} />
  else if (status?.stage === 'awaiting_calibration')
    body = <AwaitingCalibrationScreen caseId={caseId} sha={sha} onAdjust={() => setAdjusting(true)} />
  else body = <ProcessingScreen status={status} />

  return (
    <main className="mx-auto max-w-[1200px] space-y-6 p-4 lg:p-6">
      <PipelineHeader caseId={caseId} sha={sha} />
      <button type="button" onClick={onHome} className="text-sm text-slate-400 underline underline-offset-2 hover:text-slate-200">
        New case
      </button>
      {body}
    </main>
  )
}

export default function App() {
  const [caseId, setCaseId] = useState(() => caseIdFromUrl(window.location.search))
  useEffect(() => {
    const onPop = () => setCaseId(caseIdFromUrl(window.location.search))
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])
  const open = useCallback((id: string) => { pushCase(id); setCaseId(id) }, [])
  const home = useCallback(() => { pushHome(); setCaseId(null) }, [])

  if (caseId) return <CaseRouter key={caseId} caseId={caseId} onHome={home} />
  return (
    <main className="mx-auto max-w-[1200px] space-y-6 p-4 lg:p-6">
      <PipelineHeader />
      <UploadScreen onUploaded={open} onOpen={open} />
    </main>
  )
}
