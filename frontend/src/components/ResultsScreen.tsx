import { useCallback, useEffect, useState } from 'react'
import { usePageMeta } from '../lib/pageMeta'
import { Skeleton } from './ui'
import { CorrectionsLog, LocationPanel, type Correction } from './LocationPanel'
import { LanesPanel } from './LanesPanel'
import { api, BASE } from '../api'
import { groupDiagnostics } from '../lib/diagnostics'
import { speedSummary } from '../lib/speedSummary'
import { confidenceReason, diagnosticReason, plainError } from '../lib/plain'
import { TechnicalDetails } from './TechnicalDetails'
import { openingFrame } from '../lib/viewer'
import { inferredSignals } from '../lib/sampleOutcome'
import { DisputeDialog } from './DisputeDialog'
import { DisputeLog } from './DisputeLog'
import { FactsTable } from './FactsTable'
import { ReconPanel } from './ReconPanel'
import { RenderPanel } from './RenderPanel'
import { RuleCards } from './RuleCards'
import { CaseReplay } from './viewer/CaseReplay'
import { SplitBar } from './SplitBar'
import { useReplay } from '../store'
import { useVehicleTypes } from '../lib/vehicleTypes'
import type { CaseMeta, DisputeRequest, EvidenceType, Fact, ReconReport, Scene, Status, TypeChange, Verdict } from '../types'
import { TypeChangeSummary, VehicleTypesPanel, type TypeChangeBody } from './VehicleTypesPanel'
import { EvidenceNotes } from './evidence/EvidenceNotes'
import { EvidencePanel } from './evidence/EvidencePanel'
import { asset } from '../lib/asset'
import { headline, noVerdictReason } from '../lib/headline'
import { keyNumbers, resultMoment } from '../lib/keyNumbers'

/** The 3D replay (three.js, models, post-processing) is its own bundle, loaded only on a results page. */

export function ResultsScreen({ caseId, onRecalibrate, onRerun }: {
  caseId: string
  onRecalibrate?: () => void
  /** The case re-runs (vehicle types changed): hand the new status to the pipeline view. */
  onRerun?: (s: Status) => void
}) {
  const [meta, setMeta] = useState<CaseMeta | null>(null)
  usePageMeta(meta ? `Results: ${meta.location_type.replace(/_/g, ' ')}` : 'Results', 'The fault split, the 3D replay beside the original video, the rules that applied and the measured evidence.')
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
        jumpTo(openingFrame(s)) // open just before impact, with both cars in view
      })
      .catch((e: unknown) => alive && setError(plainError(e)))
    // Reconstructed (real-video) cases carry a quality report; bundled sample cases don't (so it isn't asked for).
    api.getCase(caseId).then((m) => (m.sample ? null : api.getRecon(caseId))).then((r) => alive && setRecon(r ?? null)).catch(() => alive && setRecon(null))
    api.getTypeChange(caseId).then((c) => alive && setTypeChange(c?.changed ? c : null)).catch(() => alive && setTypeChange(null))
    api.getCorrections(caseId).then((c) => alive && setCorrections(Array.isArray(c?.corrections) ? c.corrections : [])).catch(() => alive && setCorrections([]))
    return () => {
      alive = false
    }
  }, [caseId, setDuration, jumpTo])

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
      <div className="py-6">
        <p role="alert" className="max-w-xl rounded border border-bad bg-bad/50 p-4 text-bad">
          Couldn&apos;t open case “{caseId}”: {error}
          <span className="mt-1 block text-sm text-bad/80">
            Check that CrashLens is running on this computer (make dev, or make demo for the sample case), then reload
            the page.
          </span>
        </p>
      </div>
    )
  if (!meta || !scene || !verdict)
    return (
      // Same container as the loaded page, at least a screen tall, so the content and the footer don't jump when it loads.
      <div className="min-h-screen">
        <div className="space-y-6">
          <Skeleton label="Loading the case" className="h-10 w-2/3" />
          <Skeleton label="Loading the verdict" className="h-56" />
          <Skeleton label="Loading the replay" className="h-[460px]" />
        </div>
      </div>
    )

  // the footage: your own case's video; a bundled synthetic sample's rendered clip; none for the hand-made demos
  const footageUrl = recon ? `${BASE}/cases/${caseId}/video`
    : meta.case_id.startsWith('sample-') ? asset(`/samples/${meta.case_id.slice('sample-'.length)}/footage.mp4`) : null
  const brakeOnset = Object.fromEntries(verdict.facts.filter((f) => f.type === 'braking_onset').map((f) => [f.actor, f.t]))
  const dispute = (f: Fact) => { setDisputeWith(undefined); setDisputing(f) }
  const diag = groupDiagnostics(verdict.diagnostics ?? [], meta.location_type)
  const head = headline(verdict.split, verdict.split_range, verdict.confidence_level)
  const lowReason = verdict.confidence_level === 'low' && verdict.confidence_reasons?.[0] ? confidenceReason(verdict.confidence_reasons[0]) : null
  const noneReason = head.none ? noVerdictReason(verdict.facts) : null
  const rule = verdict.fired_rules.find((r) => r.primary) ?? verdict.fired_rules[0] ?? null
  const moment = resultMoment(verdict, scene)
  const momentFact = moment.factId ? verdict.facts.find((f) => f.id === moment.factId) ?? null : null
  const numbers = keyNumbers(verdict, scene)
  const applied = verdict.fired_rules.length
  return (
    <div className="pb-8">
      <section aria-label="Verdict" className="flex flex-wrap items-end justify-between gap-x-10 gap-y-4">
        <h1 className="font-serif text-[clamp(48px,6.4vw,92px)] font-[350] leading-none tracking-[-0.03em] text-ink">
          {head.lead}{head.accent && <span className="text-accent">{head.accent}</span>}
        </h1>
        <div className="max-w-[340px] pb-2 sm:text-right">
          {head.range && <p className="font-mono text-[28px] text-ink">{head.range}</p>}
          <p className="text-[15px] text-ink2">{head.none ? `${noneReason} ` : head.range ? 'at fault. ' : ''}Not legal advice.</p>
          {lowReason && <p className="mt-1 text-[14px] text-ink2">{lowReason}</p>}
        </div>
      </section>

      <section aria-label={footageUrl ? 'Replay and the original video' : 'Replay'} className="mt-8">
        <CaseReplay scene={scene} footageUrl={footageUrl} brakeOnset={brakeOnset}
                    inferred={[...new Set([...(recon?.signals_inferred ?? []), ...inferredSignals(scene, verdict.facts)])]} />
      </section>

      <section aria-label="Why" className="mt-12 flex flex-wrap items-start justify-between gap-6">
        <div className="max-w-[640px]">
          <h2 className="font-serif text-[36px] font-normal leading-tight tracking-[-0.02em] text-ink">
            {rule ? `${rule.charges} ${rule.title.charAt(0).toLowerCase()}${rule.title.slice(1)}` : 'Why there\'s no verdict'}
          </h2>
          <p className="mt-4 text-[16px] leading-relaxed text-ink2">
            {rule ? <>{rule.explanation} <a href={rule.statute_url} target="_blank" rel="noreferrer" className="text-ink underline underline-offset-4">{rule.statute}</a></> : 'Each rule says what it was missing, under Every rule it checked.'}
          </p>
        </div>
        <div className="flex gap-3">
          <button type="button" onClick={() => jumpTo(moment.t)} className="min-h-[44px] rounded border border-line3 px-5 text-[15px] text-ink hover:border-ink2">Show me</button>
          {momentFact && <button type="button" onClick={() => dispute(momentFact)} className="min-h-[44px] rounded border border-line3 px-5 text-[15px] text-ink hover:border-ink2">That&apos;s wrong</button>}
        </div>
      </section>

      {numbers.length > 0 && (
        <ul aria-label="The numbers" className="mt-12 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
          {numbers.map((x) => (
            <li key={x.label} className="border-t border-line2 pt-5">
              <p className="font-mono text-[30px] text-ink">{x.value}</p>
              <p className="mt-2 text-[16px] text-ink">{x.label}</p>
              <p className="mt-1 text-[14px] text-ink2">{x.sub}</p>
            </li>
          ))}
        </ul>
      )}

      <div className="mt-14 border-t border-line2">
        {!meta.sample && (
          <details className="acc">
            <summary><span>Add evidence <span className="ml-3 text-[14px] text-ink2">police report, photos, a witness</span></span></summary>
            <div className="pb-6"><EvidencePanel caseId={caseId} onChanged={refreshVerdict} /></div>
          </details>
        )}
        <details className="acc">
          <summary><span>Every rule it checked <span className="ml-3 text-[14px] text-ink2">{applied === 0 ? 'none applied' : `${applied} applied`}</span></span></summary>
          <div className="space-y-6 pb-6 text-[15px]">
            <SplitBar split={verdict.split} range={verdict.split_range} recovery={verdict.recovery}
                      lowConfidence={verdict.confidence_level === 'low' ? verdict.confidence_reasons ?? [] : []} />
            <EvidenceNotes verdict={verdict} onDisputeWith={(f, e) => void disputeWithEvidence(f, e)} />
            <RuleCards rules={verdict.fired_rules} facts={verdict.facts} onJump={jumpTo} onDispute={dispute} />
            {diag.checked.length > 0 && (
              <ul aria-label="How every rule was checked" className="grid gap-x-8 gap-y-4 md:grid-cols-2">
                {diag.checked.map((d) => (
                  <li key={`${d.rule_id}-${d.driver}`}>
                    <p className={d.fired ? 'font-medium text-accent-text' : 'text-ink'}>
                      {d.title} (driver {d.driver}): {d.fired ? 'applies' : 'doesn\'t apply'}
                    </p>
                    <ul className="ml-4 mt-1 list-disc text-[14px] text-ink2">
                      {d.reasons.map((r) => <li key={r}>{diagnosticReason(r)}</li>)}
                    </ul>
                  </li>
                ))}
              </ul>
            )}
            {diag.notApplicable.length > 0 && (
              <details className="acc">
                <summary>Not for this kind of road ({diag.notApplicable.length})</summary>
                <ul className="space-y-1 pb-6 text-ink2">
                  {diag.notApplicable.map(({ d, why }) => <li key={`${d.rule_id}-${d.driver}`}>{d.title} (driver {d.driver}): {why}</li>)}
                </ul>
              </details>
            )}
            {scene.vehicles.length > 0 && (
              <div aria-label="Speeds just before impact">
                <p className="font-medium text-ink">Speeds just before impact</p>
                <ul className="mt-1 font-mono text-[14px]">{speedSummary(scene.vehicles, scene.impact.t).map((line) => <li key={line}>{line}</li>)}</ul>
                <p className="mt-2 text-[14px] text-ink2">Each is the last speed seen at least 0.3 s before contact. A speed CrashLens had to assume is never shown here. After contact, the slide to rest is modeled, not measured.</p>
              </div>
            )}
            <FactsTable facts={verdict.facts} onJump={jumpTo} onDispute={dispute} />
            {actionError && <p role="alert" className="text-bad">{actionError}</p>}
            <DisputeLog disputes={verdict.disputes} onReset={reset} busy={resetting} />
            <CorrectionsLog corrections={corrections} />
            <p className="text-[14px] text-ink2">{verdict.disclaimer}</p>
          </div>
        </details>
        <details className="acc">
          <summary><span>Fix something <span className="ml-3 text-[14px] text-ink2">lane, cars, road type</span></span></summary>
          <div className="space-y-4 pb-6">
            {typeChange && <TypeChangeSummary change={typeChange} types={types} />}
            {recon && <ReconPanel report={recon} onRecalibrate={onRecalibrate} />}
            {recon && onRerun && <LocationPanel current={meta.location_type} busy={rerunning} onRerun={(l) => void rerunWithLocation(l)} />}
            {recon && onRerun && <LanesPanel current={scene.road.lanes_per_dir} busy={rerunning} onRerun={(n) => void rerunWithLanes(n)} />}
            {recon && onRerun && (
              <VehicleTypesPanel types={types} busy={rerunning} onRerun={(b) => void rerunWithTypes(b)}
                                 current={{ A: scene.vehicles[0].type, B: scene.vehicles[1].type }} />
            )}
            {recon && <RenderPanel caseId={caseId} />}
            <TechnicalDetails verdict={verdict} recon={recon} receivedAt={meta.received_at} />
          </div>
        </details>
      </div>

      {disputing && (
        <DisputeDialog
          key={disputing.id}
          fact={verdict.facts.find((f) => f.id === disputing.id) ?? disputing}
          onClose={() => setDisputing(null)}
          onSubmit={submitDispute}
          withEvidence={disputeWith}
        />
      )}
    </div>
  )
}
