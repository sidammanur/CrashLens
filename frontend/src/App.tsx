import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import { CalibrationScreen } from './components/CalibrationScreen'
import { ConfirmImpactScreen } from './components/ConfirmImpactScreen'
import { FailedPanel } from './components/FailedPanel'
import { PipelineHeader } from './components/PipelineHeader'
import { ProcessingScreen } from './components/ProcessingScreen'
import { ResultsScreen } from './components/ResultsScreen'
import { UploadScreen } from './components/UploadScreen'
import { caseIdFromUrl, pushCase, pushHome } from './lib/route'
import { useStatus } from './lib/useStatus'
import type { Status } from './types'

type Retry = 'calibrate' | 'impact' | 'reingest'

function CaseRouter({ caseId, onHome }: { caseId: string; onHome: () => void }) {
  const { status, missing, error, apply } = useStatus(caseId)
  const [sha, setSha] = useState<string | null>(null)
  const [adjusting, setAdjusting] = useState(false) // re-picking the impact time
  const [recalibrating, setRecalibrating] = useState(false) // back to the calibration tool from results/failure
  const [retry, setRetry] = useState<Retry | null>(null)
  const [retryError, setRetryError] = useState<string | null>(null)
  const failed = status?.stage === 'failed'

  // What a failed case can retry: calibration if detections exist, the impact pick if analysis exists, else ingest.
  useEffect(() => {
    if (!failed) return
    let alive = true
    setRetry(null)
    api.getDetections(caseId)
      .then(() => alive && setRetry('calibrate'))
      .catch(() => api.getVideoInfo(caseId).then(() => alive && setRetry('impact')).catch(() => alive && setRetry('reingest')))
    return () => { alive = false }
  }, [caseId, failed])

  useEffect(() => {
    let alive = true
    setSha(null)
    api.getCase(caseId).then((m) => alive && setSha(m.evidence_sha256)).catch(() => undefined)
    return () => { alive = false }
  }, [caseId])

  const confirmed = (s: Status) => { setAdjusting(false); setRecalibrating(false); apply(s) }
  const reingest = () => {
    setRetryError(null)
    api.reingest(caseId).then(apply).catch((e: unknown) => setRetryError(e instanceof Error ? e.message : String(e)))
  }

  // Cases without a pipeline status are bundled results-only cases (it has its own header).
  if (missing) return <ResultsScreen caseId={caseId} />
  if (status?.stage === 'done' && !recalibrating && !adjusting)
    return <ResultsScreen caseId={caseId} onRecalibrate={() => setRecalibrating(true)} />

  const stage = status?.stage
  const calibrationStage = stage === 'awaiting_calibration' || ((stage === 'done' || failed) && recalibrating)
  let body
  if (error) body = <p role="alert" className="text-red-300">Lost contact with the API: {error}</p>
  else if (adjusting && (stage === 'awaiting_calibration' || stage === 'done' || failed))
    body = <ConfirmImpactScreen caseId={caseId} onConfirmed={confirmed} />
  else if (failed && !recalibrating)
    body = (
      <FailedPanel
        message={status.message} onHome={onHome} retryError={retryError} retry={retry}
        onRetry={retry === 'calibrate' ? () => setRecalibrating(true) : retry === 'impact' ? () => setAdjusting(true) : reingest}
      />
    )
  else if (stage === 'awaiting_impact') body = <ConfirmImpactScreen caseId={caseId} onConfirmed={confirmed} />
  else if (calibrationStage)
    body = <CalibrationScreen caseId={caseId} sha={sha} onSubmitted={confirmed} onAdjustImpact={() => setAdjusting(true)} />
  else body = <ProcessingScreen status={status} />

  return (
    <main className="mx-auto max-w-[1400px] space-y-6 p-4 lg:p-6">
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
