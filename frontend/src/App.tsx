import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import { CaseHeader } from './components/CaseHeader'
import { DisputeDialog } from './components/DisputeDialog'
import { DisputeLog } from './components/DisputeLog'
import { FactsTable } from './components/FactsTable'
import { ReplayCanvas } from './components/ReplayCanvas'
import { RuleCards } from './components/RuleCards'
import { SplitBar } from './components/SplitBar'
import { Timeline } from './components/Timeline'
import { useReplay } from './store'
import type { CaseMeta, DisputeRequest, Fact, Scene, Verdict } from './types'

export const DEMO_CASE = 'demo-left-turn'

/** Case to open: ?case=<id>; ?cached=1 (or no param) opens the bundled demo case. */
export function caseIdFromUrl(search: string): string {
  const q = new URLSearchParams(search)
  return q.get('case') ?? DEMO_CASE
}

export default function App() {
  const caseId = caseIdFromUrl(window.location.search)
  const [meta, setMeta] = useState<CaseMeta | null>(null)
  const [scene, setScene] = useState<Scene | null>(null)
  const [verdict, setVerdict] = useState<Verdict | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [disputing, setDisputing] = useState<Fact | null>(null)
  const [resetting, setResetting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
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
      .catch((e: unknown) => alive && setError(e instanceof Error ? e.message : String(e)))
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

  const reset = useCallback(async () => {
    setResetting(true)
    setActionError(null)
    try {
      setVerdict(await api.resetDisputes(caseId))
    } catch (e) {
      setActionError(e instanceof Error ? e.message : String(e))
    } finally {
      setResetting(false)
    }
  }, [caseId])

  if (error)
    return (
      <main className="p-6">
        <p role="alert" className="max-w-xl rounded border border-red-800 bg-red-950/50 p-4 text-red-200">
          Could not load case “{caseId}”: {error}
          <span className="mt-1 block text-sm text-red-300/80">
            Is the API running on :8000? Start it with{' '}
            <code className="font-mono">backend/.venv/bin/uvicorn crashlens.api:app --app-dir backend --port 8000</code>
          </span>
        </p>
      </main>
    )
  if (!meta || !scene || !verdict)
    return (
      <main className="p-6">
        <p className="text-slate-400" role="status">Loading case…</p>
      </main>
    )

  return (
    <main className="mx-auto max-w-[1600px] space-y-6 p-4 lg:p-6">
      <CaseHeader meta={meta} />

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(320px,400px)]">
        <div className="min-w-0 space-y-6">
          <ReplayCanvas scene={scene} />
          <div className="pb-4">
            <Timeline impactT={scene.impact.t} />
          </div>
        </div>
        <aside className="min-w-0 space-y-4">
          <SplitBar split={verdict.split} range={verdict.split_range} recovery={verdict.recovery} />
          <RuleCards rules={verdict.fired_rules} facts={verdict.facts} onJump={jumpTo} onDispute={setDisputing} />
        </aside>
      </div>

      <FactsTable facts={verdict.facts} onJump={jumpTo} onDispute={setDisputing} />
      {actionError && <p role="alert" className="text-sm text-red-300">{actionError}</p>}
      <DisputeLog disputes={verdict.disputes} onReset={reset} busy={resetting} />

      <footer className="border-t border-slate-800 pt-4 text-xs text-slate-500">{verdict.disclaimer}</footer>

      {disputing && (
        <DisputeDialog
          key={disputing.id}
          fact={verdict.facts.find((f) => f.id === disputing.id) ?? disputing}
          onClose={() => setDisputing(null)}
          onSubmit={submitDispute}
        />
      )}
    </main>
  )
}
