import { useEffect, useRef, useState } from 'react'
import { Skeleton } from '../ui'
import { focusRing, reducedMotion } from '../../lib/ui'
import { verdictDisplay } from '../../lib/verdictDisplay'

/** Demo "What if the light was yellow?": a recorded run of the real dispute engine on the bundled red-light sample
 * (backend/scripts/landing_media.py --disputes): first the user's word alone, then a second video. Steps through on its
 * own while in view (still under reduced motion); either step can be chosen. */

interface Summary {
  status: string
  split: { A: number; B: number } | null
  split_range: { A: [number, number]; B: [number, number] } | null
  confidence_level: string | null
  confidence_reasons: string[]
  fired: { title: string; charges: string; statute: string }[]
}
interface Recording {
  fact: { id: string; actor: string; old: string; new: string }
  steps: { evidence: string; outcome: string; before: Summary; after: Summary }[]
}

const EVIDENCE = { user_word: 'Your word: it was yellow', second_video: 'A second video: it was yellow' } as const
const OUTCOME = {
  contested: 'Contested: your word alone is weaker than what the video showed, so the fact stands and is marked disputed.',
  flipped: 'Corrected: the second video outweighs the reading, so the fact changes and the verdict recomputes.',
} as const

function Verdict({ s, label }: { s: Summary; label: string }) {
  const v = verdictDisplay(s.split, s.split_range, s.confidence_level === 'low' ? ['see the reasons in the case'] : [])
  return (
    <div className="rounded-lg border border-slate-800 bg-white p-4">
      <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate-500">{label}</p>
      <p aria-label={v.aria} className="mt-2 flex items-baseline gap-2">
        {v.lead && <span className={`font-mono text-lg ${v.lead === 'A' ? 'text-driverA' : 'text-driverB'}`}>{v.lead} ·</span>}
        <span className="font-sans text-4xl font-extralight tracking-[-0.04em] text-slate-100">{v.kind === 'none' ? 'no split' : v.big}</span>
        {v.unit && <span className="font-mono text-sm text-slate-500">{v.unit}</span>}
      </p>
      <p className="mt-1 font-mono text-xs text-slate-500">
        {s.fired.length ? s.fired.map((r) => `${r.title} (${r.charges})`).join(' · ') : 'No rule fires: not enough evidence'}
      </p>
    </div>
  )
}

export function DemoDispute() {
  const [rec, setRec] = useState<Recording | null>(null)
  const [step, setStep] = useState(0)
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => {
    let alive = true
    fetch('/landing/samples/red-light.disputes.json').then((r) => (r.ok ? r.json() : null)).then((d) => alive && d && setRec(d)).catch(() => undefined)
    return () => { alive = false }
  }, [])
  // the scripted playthrough: alternate the two kinds of evidence while the window is on screen
  useEffect(() => {
    if (!rec || reducedMotion() || typeof IntersectionObserver === 'undefined' || !box.current) return
    let timer = 0
    const io = new IntersectionObserver(([e]) => {
      window.clearInterval(timer)
      if (e.isIntersecting) timer = window.setInterval(() => setStep((k) => (k + 1) % rec.steps.length), 4000)
    })
    io.observe(box.current)
    return () => { io.disconnect(); window.clearInterval(timer) }
  }, [rec])
  if (!rec) return <div ref={box} className="p-6"><Skeleton label="Loading the recorded dispute" className="h-64" /></div>
  const s = rec.steps[step]
  return (
    <div ref={box} className="space-y-4 bg-white p-6">
      <p className="text-sm text-slate-300">
        Fact <span className="font-mono">{rec.fact.id}</span>: driver {rec.fact.actor}’s light at the stop line was
        <span className="font-mono"> {rec.fact.old}</span>, worked out from A’s light.
      </p>
      <div role="radiogroup" aria-label="Dispute it with" className="flex flex-wrap gap-2">
        {rec.steps.map((x, k) => (
          <button key={x.evidence} type="button" role="radio" aria-checked={k === step} onClick={() => setStep(k)}
                  className={`border px-3 py-2 font-mono text-xs uppercase tracking-[0.1em] ${focusRing} ${k === step ? 'border-accent bg-accent-soft text-accent' : 'border-slate-700 text-slate-400'}`}>
            {EVIDENCE[x.evidence as keyof typeof EVIDENCE] ?? x.evidence}
          </button>
        ))}
      </div>
      <p role="status" className="text-sm text-slate-300">{OUTCOME[s.outcome as keyof typeof OUTCOME] ?? s.outcome}</p>
      <div className="grid gap-3 sm:grid-cols-2">
        <Verdict s={s.before} label="Before" />
        <Verdict s={s.after} label="After" />
      </div>
      <p className="font-mono text-xs text-slate-500">Recorded from the real dispute engine on the synthetic red-light sample.</p>
    </div>
  )
}
