import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import { api } from './api'
import { LocalHeader } from './components/local/LocalHeader'
import { LocalHome } from './components/local/LocalHome'
import { StepBar } from './components/local/StepBar'
import { FailedPanel } from './components/FailedPanel'
import { ProcessingScreen } from './components/ProcessingScreen'
import { TopBar } from './components/TopBar'
import { Website } from './components/site/Website'
import { SiteFooter } from './components/SiteFooter'
import { caseIdFromUrl, initialCase, pushCase, pushHome, pushPage } from './lib/route'
import { stepOf, type StepIndex } from './lib/steps'
import { useStatus } from './lib/useStatus'
import type { Status } from './types'
import { plainError } from './lib/plain'
import { STATIC } from './lib/asset'

// The landing ships alone; every other screen loads when it is opened (Lighthouse: the hero still is the LCP).
const CalibrationScreen = lazy(() => import('./components/CalibrationScreen').then((m) => ({ default: m.CalibrationScreen })))
const ConfirmImpactScreen = lazy(() => import('./components/ConfirmImpactScreen').then((m) => ({ default: m.ConfirmImpactScreen })))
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
  // a finished step can be clicked: the moment re-picks the impact; the lane or the other car re-opens calibration
  const onBack = (k: StepIndex) => { if (k === 1) setAdjusting(true); else if (k === 2 || k === 3) { setCalStep(k === 3 ? 'other' : 'lane'); setRecalibrating(true) } }
  const reingest = () => {
    setRetryError(null)
    setRetrying(true)
    api.reingest(caseId).then(apply).catch((e: unknown) => setRetryError(plainError(e))).finally(() => setRetrying(false))
  }

  // Cases without a pipeline status are bundled results-only cases (it has its own header).
  const shell = (step: StepIndex, inner: React.ReactNode, progress = 0) => (
    <>
      <LocalHeader onHome={onHome} inCase />
      <main className="mx-auto min-h-screen max-w-[1200px] px-5 pb-16">
        <StepBar current={step} progress={progress} onBack={onBack} />
        <div className="mt-8">{inner}</div>
      </main>
    </>
  )
  if (missing) return shell(4, <ResultsScreen caseId={caseId} />)
  const calibrated = (s: Status) => confirmed(s)
  if (status?.stage === 'done' && !recalibrating && !adjusting)
    return shell(4, <ResultsScreen caseId={caseId} onRecalibrate={() => setRecalibrating(true)} onRerun={apply} />)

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
  else body = <ProcessingScreen status={status} caseId={caseId} />

  const step = stepOf(stage, { adjusting, calibrating: calibrationStage && !adjusting, calStep })
  return shell(step, body, step === 4 ? Math.min(1, (status?.percent ?? 0) / 100) : 0)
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
        <Suspense fallback={<Wait />}><CaseRouter key={caseId} caseId={caseId} onHome={home} /></Suspense>
        {dropping && (
          <div className="pointer-events-none fixed inset-0 z-40 flex items-center justify-center border-4 border-dashed border-accent bg-page/90 text-lg font-semibold text-accent-text">
            Drop the video to start a new case
          </div>
        )}
        <SiteFooter />
      </>
    )
  // the public build keeps the landing page (its own header and footer); a ?case= link there shows run-it-yourself
  if (STATIC) return page === 'analyze' ? <><TopBar onHome={home} onPick={startUpload} /><Suspense fallback={<Wait />}><AnalyzePage initialFile={null} onUploaded={open} onOpen={open} /></Suspense><SiteFooter /></> : <Website />
  // localhost opens on "Drop a clip here": someone who cloned the repo already knows what this is
  return (
    <>
      <LocalHeader onHome={home} inCase={false} />
      <LocalHome key={pendingFile ? pendingFile.name : 'empty'} initialFile={pendingFile} onUploaded={open} onOpen={open} />
    </>
  )
}
