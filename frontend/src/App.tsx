import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import { api } from './api'
import { CaseStepper } from './components/CaseStepper'
import { FailedPanel } from './components/FailedPanel'
import { PipelineHeader } from './components/PipelineHeader'
import { ProcessingScreen } from './components/ProcessingScreen'
import { TopBar } from './components/TopBar'
import { Website } from './components/site/Website'
import { SiteFooter } from './components/SiteFooter'
import { caseIdFromUrl, initialCase, pushCase, pushHome, pushPage } from './lib/route'
import { stepOf } from './lib/steps'
import { useStatus } from './lib/useStatus'
import type { Status } from './types'
import { plainError } from './lib/plain'
import { STATIC } from './lib/asset'

// The landing ships alone; every other screen loads when it is opened (Lighthouse: the hero still is the LCP).
const CalibrationScreen = lazy(() => import('./components/CalibrationScreen').then((m) => ({ default: m.CalibrationScreen })))
const ConfirmImpactScreen = lazy(() => import('./components/ConfirmImpactScreen').then((m) => ({ default: m.ConfirmImpactScreen })))
const EvidenceStep = lazy(() => import('./components/EvidenceStep').then((m) => ({ default: m.EvidenceStep })))
const ResultsScreen = lazy(() => import('./components/ResultsScreen').then((m) => ({ default: m.ResultsScreen })))
const AnalyzePage = lazy(() => import('./components/AnalyzePage').then((m) => ({ default: m.AnalyzePage })))
const CreditsPage = lazy(() => import('./components/pages/CreditsPage').then((m) => ({ default: m.CreditsPage })))
const HowItWorksPage = lazy(() => import('./components/pages/HowItWorksPage').then((m) => ({ default: m.HowItWorksPage })))
const SamplesPage = lazy(() => import('./components/pages/SamplesPage').then((m) => ({ default: m.SamplesPage })))
const Wait = () => <main aria-busy="true" className="min-h-[60vh]" />

type Retry = 'calibrate' | 'impact' | 'reingest'

function CaseRouter({ caseId, onHome }: { caseId: string; onHome: () => void }) {
  const [calStep, setCalStep] = useState<'lane' | 'other'>('lane')
  const { status, missing, error, apply } = useStatus(caseId)
  const [sha, setSha] = useState<string | null>(null)
  const [adjusting, setAdjusting] = useState(false) // re-picking the impact time
  const [recalibrating, setRecalibrating] = useState(false) // back to the calibration tool from results/failure
  const [retry, setRetry] = useState<Retry | null>(null)
  const [retryError, setRetryError] = useState<string | null>(null)
  const [retrying, setRetrying] = useState(false)
  // The optional evidence step: offered once, after the first calibration, while the analysis runs.
  const [offerEvidence, setOfferEvidence] = useState(false)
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
    setRetrying(true)
    api.reingest(caseId).then(apply).catch((e: unknown) => setRetryError(plainError(e))).finally(() => setRetrying(false))
  }

  // Cases without a pipeline status are bundled results-only cases (it has its own header).
  if (missing) return <ResultsScreen caseId={caseId} />
  const calibrated = (s: Status) => { if (!recalibrating) setOfferEvidence(true); confirmed(s) }
  const evidenceStep = offerEvidence && !failed && !error && !recalibrating && !adjusting
  if (status?.stage === 'done' && !recalibrating && !adjusting && !evidenceStep)
    return <ResultsScreen caseId={caseId} onRecalibrate={() => setRecalibrating(true)} onRerun={apply} />

  const stage = status?.stage
  const calibrationStage = stage === 'awaiting_calibration' || ((stage === 'done' || failed) && recalibrating)
  let body
  if (error) body = <p role="alert" className="text-bad">Lost contact with CrashLens on this computer: {plainError(error)} Check that it is still running, then reload the page.</p>
  else if (adjusting && (stage === 'awaiting_calibration' || stage === 'done' || failed))
    body = <ConfirmImpactScreen caseId={caseId} onConfirmed={confirmed} />
  else if (failed && !recalibrating)
    body = (
      <FailedPanel
        message={status.message} onHome={onHome} retryError={retryError} retry={retry} busy={retrying}
        onRetry={retry === 'calibrate' ? () => setRecalibrating(true) : retry === 'impact' ? () => setAdjusting(true) : reingest}
      />
    )
  else if (stage === 'awaiting_impact') body = <ConfirmImpactScreen caseId={caseId} onConfirmed={confirmed} />
  else if (calibrationStage)
    body = <CalibrationScreen caseId={caseId} sha={sha} onSubmitted={calibrated} onAdjustImpact={() => setAdjusting(true)} onStep={setCalStep} />
  else if (evidenceStep) body = <EvidenceStep caseId={caseId} status={status} onNext={() => setOfferEvidence(false)} />
  else body = <ProcessingScreen status={status} />

  return (
    // At least a screen tall: before the case's status arrives this is nearly empty, and the footer must not start on
    // screen and then jump (layout shift).
    <main className="mx-auto min-h-screen max-w-[1200px] space-y-4 px-4 pb-4 lg:px-8 lg:pb-6">
      <CaseStepper current={stepOf(stage, { adjusting, calibrating: calibrationStage && !adjusting, evidence: evidenceStep && !calibrationStage, calStep })} />
      {!(calibrationStage && !adjusting && !error && !(failed && !recalibrating)) && <PipelineHeader caseId={caseId} sha={sha} />}
      {body}
    </main>
  )
}

export default function App() {
  // The static site has no cases to open (no server): a ?case= link shows the run-it-locally page instead.
  const [caseId, setCaseId] = useState(() => (STATIC ? null : initialCase(window.location.search)))
  const [pendingFile, setPendingFile] = useState<File | null>(null)
  const [dropping, setDropping] = useState(false)
  const [page, setPage] = useState(() => {
    const q = new URLSearchParams(window.location.search)
    return STATIC && q.get('case') ? 'analyze' : q.get('page')
  })
  useEffect(() => {
    const onPop = () => {
      setCaseId(STATIC ? null : caseIdFromUrl(window.location.search))
      setPage(new URLSearchParams(window.location.search).get('page'))
    }
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])
  const open = useCallback((id: string) => { pushCase(id); setPendingFile(null); setCaseId(id) }, [])
  const home = useCallback(() => { pushHome(); setPage(null); setCaseId(null) }, [])
  const startUpload = useCallback((f: File) => { setPendingFile(f); pushPage('analyze'); setPage('analyze'); setCaseId(null) }, [])

  // On a case page, dropping a video anywhere starts a new upload with that file.
  useEffect(() => {
    if (!caseId) return
    const over = (e: DragEvent) => { if (e.dataTransfer?.types.includes('Files')) { e.preventDefault(); setDropping(true) } }
    const leave = (e: DragEvent) => { if (e.relatedTarget === null) setDropping(false) }
    const drop = (e: DragEvent) => {
      const f = e.dataTransfer?.files?.[0]
      setDropping(false)
      if (f) { e.preventDefault(); startUpload(f) }
    }
    window.addEventListener('dragover', over)
    window.addEventListener('dragleave', leave)
    window.addEventListener('drop', drop)
    return () => {
      window.removeEventListener('dragover', over)
      window.removeEventListener('dragleave', leave)
      window.removeEventListener('drop', drop)
    }
  }, [caseId, startUpload])

  if (page === 'credits' || page === 'how-it-works' || page === 'samples')
    return (
      <>
        <TopBar onHome={home} onPick={startUpload} />
        <Suspense fallback={<Wait />}>{page === 'credits' ? <CreditsPage /> : page === 'samples' ? <SamplesPage /> : <HowItWorksPage />}</Suspense>
        <SiteFooter />
      </>
    )
  if (caseId)
    return (
      <>
        <TopBar onHome={home} onPick={startUpload} />
        <Suspense fallback={<Wait />}><CaseRouter key={caseId} caseId={caseId} onHome={home} /></Suspense>
        {dropping && (
          <div className="pointer-events-none fixed inset-0 z-40 flex items-center justify-center border-4 border-dashed border-accent bg-page/90 text-lg font-semibold text-accent-text">
            Drop the video to start a new case
          </div>
        )}
        <SiteFooter />
      </>
    )
  // the landing page draws its own header and footer (docs/redesign/kit/mockup/website.html)
  if (page !== 'analyze') return <Website />
  return (
    <>
      <TopBar onHome={home} onPick={startUpload} />
      <Suspense fallback={<Wait />}><AnalyzePage initialFile={pendingFile} onUploaded={open} onOpen={open} /></Suspense>
      <SiteFooter />
    </>
  )
}
