import { lazy, Suspense, useCallback, useEffect, useState, type ReactNode } from 'react'
import { usePageMeta } from '../lib/pageMeta'
import { Skeleton } from './ui'
import { AppWindow } from './system'
import { CorrectionsLog, LocationPanel, type Correction } from './LocationPanel'
import { LanesPanel } from './LanesPanel'
import { api } from '../api'
import { groupDiagnostics } from '../lib/diagnostics'
import { speedSummary } from '../lib/speedSummary'
import { diagnosticReason, plainError } from '../lib/plain'
import { TechnicalDetails } from './TechnicalDetails'
import { CaseHeader } from './CaseHeader'
import { DisputeDialog } from './DisputeDialog'
import { DisputeLog } from './DisputeLog'
import { FactsTable } from './FactsTable'
import { ReconPanel } from './ReconPanel'
import { RenderPanel } from './RenderPanel'
import { RuleCards } from './RuleCards'
import { SourceVideo } from './SourceVideo'
import { SplitBar } from './SplitBar'
import { Timeline } from './Timeline'
import { useReplay } from '../store'
import { useVehicleTypes } from '../lib/vehicleTypes'
import type { CaseMeta, DisputeRequest, EvidenceType, Fact, ReconReport, Scene, Status, TypeChange, Verdict } from '../types'
import { TypeChangeSummary, VehicleTypesPanel, type TypeChangeBody } from './VehicleTypesPanel'
import { EvidenceNotes } from './evidence/EvidenceNotes'
import { EvidencePanel } from './evidence/EvidencePanel'

/** The 3D replay (three.js, models, post-processing) is its own bundle, loaded only on a results page. */
const ReplayCanvas = lazy(() => import('./ReplayCanvas').then((m) => ({ default: m.ReplayCanvas })))

/** A numbered section of the results page (design B: mono number, then the title). */
function Section({ n, title, children }: { n: number; title: string; children: ReactNode }) {
  const id = `results-${n}`
  return (
    <section aria-labelledby={id} className="mt-12">
      <h2 id={id} className="mb-4 flex items-baseline gap-3 text-2xl">
        <span className="font-mono text-sm font-normal text-slate-500">0{n}</span>{title}
      </h2>
      {children}
    </section>
  )
}

export function ResultsScreen({ caseId, onRecalibrate, onRerun }: {
  caseId: string
  onRecalibrate?: () => void
  /** The case re-runs (vehicle types changed): hand the new status to the pipeline view. */
  onRerun?: (s: Status) => void
}) {
  const [meta, setMeta] = useState<CaseMeta | null>(null)
  usePageMeta(meta ? `Results · ${meta.location_type.replace(/_/g, ' ')}` : 'Results', 'The fault split, the 3D replay beside the original video, the rules that applied and the measured evidence.')
  const [scene, setScene] = useState<Scene | null>(null)
  const [verdict, setVerdict] = useState<Verdict | null>(null)
  const [recon, setRecon] = useState<ReconReport | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [disputing, setDisputing] = useState<Fact | null>(null)
  const [disputeWith, setDisputeWith] = useState<{ type: EvidenceType; sha256: string; id: string } | undefined>(undefined)
  const [resetting, setResetting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [typeChange, setTypeChange] = useState<TypeChange | null>(null)
  const [corrections, setCorrections] = useState<Correction[]>([])
  const [rerunning, setRerunning] = useState(false)
  const types = useVehicleTypes()
  const setDuration = useReplay((s) => s.setDuration)
  const jumpTo = useReplay((s) => s.jumpTo)

  useEffect(() => {
    let alive = true
    Promise.all([api.getCase(caseId), api.getScene(caseId), api.getVerdict(caseId)])
      .then(([m, s, v]) => {
        if (!alive) return
        setMeta(m)
        setScene(s)
        setVerdict(v)
        setDuration(s.duration_s)
      })
      .catch((e: unknown) => alive && setError(plainError(e)))
    // Reconstructed (real-video) cases carry a quality report; bundled sample cases don't (so it isn't asked for).
    api.getCase(caseId).then((m) => (m.sample ? null : api.getRecon(caseId))).then((r) => alive && setRecon(r ?? null)).catch(() => alive && setRecon(null))
    api.getTypeChange(caseId).then((c) => alive && setTypeChange(c?.changed ? c : null)).catch(() => alive && setTypeChange(null))
    api.getCorrections(caseId).then((c) => alive && setCorrections(Array.isArray(c?.corrections) ? c.corrections : [])).catch(() => alive && setCorrections([]))
    return () => {
      alive = false
    }
  }, [caseId, setDuration])

  const submitDispute = useCallback(
    async (req: DisputeRequest) => {
      const res = await api.postDispute(caseId, req)
      setVerdict(res.verdict)
      setDisputing(null)
    },
    [caseId],
  )

  const rerunWithTypes = useCallback(async (body: TypeChangeBody) => {
    if (!onRerun) return
    setRerunning(true)
    setActionError(null)
    try {
      onRerun(await api.postVehicleTypes(caseId, body))
    } catch (e) {
      setActionError(plainError(e))
      setRerunning(false)
    }
  }, [caseId, onRerun])

  const rerunWithLocation = useCallback(async (location: string) => {
    if (!onRerun) return
    setRerunning(true)
    setActionError(null)
    try {
      onRerun(await api.postLocation(caseId, location))
    } catch (e) {
      setActionError(plainError(e))
      setRerunning(false)
    }
  }, [caseId, onRerun])

  const rerunWithLanes = useCallback(async (n: number) => {
    if (!onRerun) return
    setRerunning(true)
    setActionError(null)
    try {
      onRerun(await api.postLanes(caseId, n))
    } catch (e) {
      setActionError(plainError(e))
      setRerunning(false)
    }
  }, [caseId, onRerun])

  // Evidence added, annotated or deleted: the verdict recomputes; rule cards flash where a contribution changed.
  const refreshVerdict = useCallback(() => { api.getVerdict(caseId).then(setVerdict).catch(() => undefined) }, [caseId])
  const disputeWithEvidence = useCallback(async (factId: string, evidenceId: string) => {
    const f = verdict?.facts.find((x) => x.id === factId)
    if (!f) return
    const list = await api.listEvidence(caseId)
    const it = list.items.find((i) => i.id === evidenceId)
    const type: EvidenceType = it?.kind === 'police_report' ? 'police_report' : it?.kind === 'witness' ? 'witness' : 'photo'
    setDisputeWith(it ? { type, sha256: it.sha256, id: it.id } : undefined)
    setDisputing(f)
  }, [caseId, verdict])

  const reset = useCallback(async () => {
    setResetting(true)
    setActionError(null)
    try {
      setVerdict(await api.resetDisputes(caseId))
    } catch (e) {
      setActionError(plainError(e))
    } finally {
      setResetting(false)
    }
  }, [caseId])

  if (error)
    return (
      <main className="p-6">
        <p role="alert" className="max-w-xl rounded border border-red-800 bg-red-950/50 p-4 text-red-200">
          Couldn&apos;t open case “{caseId}”: {error}
          <span className="mt-1 block text-sm text-red-300/80">
            Check that CrashLens is running on this computer (make dev, or make demo for the sample case), then reload
            the page.
          </span>
        </p>
      </main>
    )
  if (!meta || !scene || !verdict)
    return (
      // Same container as the loaded page, at least a screen tall, so the content and the footer don't jump when it loads.
      <main className="mx-auto min-h-screen max-w-[1200px] px-4 pb-8 lg:px-8">
        <div className="space-y-6 pt-6">
          <Skeleton label="Loading the case" className="h-10 w-2/3" />
          <Skeleton label="Loading the verdict" className="h-56" />
          <Skeleton label="Loading the replay" className="h-[460px]" />
        </div>
      </main>
    )

  const brakeOnset = Object.fromEntries(verdict.facts.filter((f) => f.type === 'braking_onset').map((f) => [f.actor, f.t]))
  const dispute = (f: Fact) => { setDisputeWith(undefined); setDisputing(f) }
  const diag = groupDiagnostics(verdict.diagnostics ?? [], meta.location_type)
  return (
    <main className="mx-auto max-w-[1200px] px-4 pb-8 lg:px-8">
      <CaseHeader meta={meta} />

      <div className="mt-6 grid overflow-hidden rounded-lg border border-slate-800 bg-slate-900 shadow-hair lg:grid-cols-[1.2fr_1fr]">
        <SplitBar split={verdict.split} range={verdict.split_range} recovery={verdict.recovery}
                  lowConfidence={verdict.confidence_level === 'low' ? verdict.confidence_reasons ?? [] : []} />
        <div className="space-y-4 border-t border-slate-800 p-6 lg:border-l lg:border-t-0 lg:p-8">
          {scene.vehicles.length > 0 && (
            <div className="text-sm text-slate-200" aria-label="Speeds just before impact">
              <p className="font-semibold">Speeds just before impact</p>
              <ul className="mt-1 font-mono">
                {speedSummary(scene.vehicles, scene.impact.t).map((line) => <li key={line}>{line}</li>)}
              </ul>
              <p className="mt-2 text-xs text-slate-500">
                Each is the last speed seen at least 0.3 s before contact. A speed CrashLens had to assume is never shown here.
                After contact, the cars&apos; slide to rest is modelled, not measured.
              </p>
            </div>
          )}
          <p className="text-xs text-slate-500">{verdict.disclaimer}</p>
        </div>
      </div>

      <Section n={2} title="Replay and the original video">
        <div className={recon ? 'grid items-start gap-6 xl:grid-cols-2' : ''}>
          <AppWindow title={`crashlens · case ${meta.case_id} · ${meta.location_type.replace(/_/g, ' ')} · replay`}>
            <Suspense fallback={<Skeleton label="Loading the 3D replay" className="h-[460px] lg:h-[540px]" />}>
              <ReplayCanvas scene={scene} inferred={recon?.signals_inferred ?? []} brakeOnset={brakeOnset} />
            </Suspense>
          </AppWindow>
          {recon && <SourceVideo caseId={caseId} offset={scene.clip_offset_s} />}
        </div>
        <div className="mt-4">
          <Timeline impactT={scene.impact.t} signal={scene.signals.find((s) => s.faces === 'A')} />
        </div>
      </Section>

      <Section n={3} title="Why: the rules that applied">
        <div className="space-y-4">
          <EvidenceNotes verdict={verdict} onDisputeWith={(f, e) => void disputeWithEvidence(f, e)} />
          <RuleCards rules={verdict.fired_rules} facts={verdict.facts} onJump={jumpTo} onDispute={dispute} />
          {verdict.diagnostics && verdict.diagnostics.length > 0 && (
            <details open={verdict.status === 'insufficient_evidence'} className="acc text-sm">
              <summary>
                {verdict.status === 'insufficient_evidence' ? 'Why no rule applied' : 'How every rule was checked'}
              </summary>
              <ul className="grid gap-x-8 gap-y-4 pb-6 md:grid-cols-2">
                {diag.checked.map((d) => (
                  <li key={`${d.rule_id}-${d.driver}`}>
                    <p className={d.fired ? 'font-semibold text-amber-200' : 'text-slate-200'}>
                      {d.title} ({d.driver === 'A' ? 'Vehicle A' : 'Vehicle B'}): {d.fired ? 'applies' : 'does not apply'}
                    </p>
                    <ul className="ml-4 mt-1 list-disc text-xs text-slate-400">
                      {d.reasons.map((r) => <li key={r}>{diagnosticReason(r)}</li>)}
                    </ul>
                  </li>
                ))}
              </ul>
              {diag.notApplicable.length > 0 && (
                <details className="acc mb-6">
                  <summary>Not applicable here ({diag.notApplicable.length})</summary>
                  <ul className="space-y-1 pb-6 text-slate-400">
                    {diag.notApplicable.map(({ d, why }) => (
                      <li key={`${d.rule_id}-${d.driver}`}>
                        {d.title} ({d.driver === 'A' ? 'Vehicle A' : 'Vehicle B'}): {why}
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </details>
          )}
        </div>
      </Section>

      <Section n={4} title="What the evidence shows">
        <div className="space-y-4">
          <FactsTable facts={verdict.facts} onJump={jumpTo} onDispute={dispute} />
          {actionError && <p role="alert" className="text-sm text-red-300">{actionError}</p>}
          <DisputeLog disputes={verdict.disputes} onReset={reset} busy={resetting} />
          <CorrectionsLog corrections={corrections} />
        </div>
      </Section>

      {!meta.sample && (
        <Section n={5} title="Add evidence and export">
          <EvidencePanel caseId={caseId} onChanged={refreshVerdict} />
        </Section>
      )}

      <Section n={meta.sample ? 5 : 6} title="Reconstruction details">
        <div className="space-y-4">
          {typeChange && <TypeChangeSummary change={typeChange} types={types} />}
          {recon && <ReconPanel report={recon} onRecalibrate={onRecalibrate} />}
          {recon && onRerun && <LocationPanel current={meta.location_type} busy={rerunning} onRerun={(l) => void rerunWithLocation(l)} />}
          {recon && onRerun && <LanesPanel current={scene.road.lanes_per_dir} busy={rerunning} onRerun={(n) => void rerunWithLanes(n)} />}
          {recon && onRerun && (
            <VehicleTypesPanel types={types} busy={rerunning} onRerun={(b) => void rerunWithTypes(b)}
                               current={{ A: scene.vehicles[0].type, B: scene.vehicles[1].type }} />
          )}
          {recon && <RenderPanel caseId={caseId} />}
          <TechnicalDetails verdict={verdict} recon={recon} />
        </div>
      </Section>

      {disputing && (
        <DisputeDialog
          key={disputing.id}
          fact={verdict.facts.find((f) => f.id === disputing.id) ?? disputing}
          onClose={() => setDisputing(null)}
          onSubmit={submitDispute}
          withEvidence={disputeWith}
        />
      )}
    </main>
  )
}
