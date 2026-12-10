import { useEffect, useRef, useState } from 'react'
import { evidenceWindow, formatFields } from '../lib/format'
import type { Fact, FiredRule } from '../types'
import { ConfidenceBar } from './ConfidenceBar'
import { StatusBadge } from './StatusBadge'

interface Props {
  rule: FiredRule
  facts: Fact[]
  onJump: (t: number) => void
  onDispute: (fact: Fact) => void
}

export function RuleCard({ rule, facts, onJump, onDispute }: Props) {
  const [flash, setFlash] = useState(false)
  const last = useRef(rule.contribution)
  useEffect(() => {
    if (last.current === rule.contribution) return
    last.current = rule.contribution
    setFlash(true)
    const id = setTimeout(() => setFlash(false), 1800)
    return () => clearTimeout(id)
  }, [rule.contribution])

  const color = rule.charges === 'A' ? 'driverA' : 'driverB'
  const text = rule.charges === 'A' ? 'text-driverA' : 'text-driverB'
  const evidence = rule.fact_ids.map((id) => facts.find((f) => f.id === id)).filter((f): f is Fact => !!f)

  return (
    <article
      aria-label={`${rule.title}, charged to driver ${rule.charges}`}
      data-flash={flash}
      className={`rounded-md border bg-slate-900 p-3 ${flash ? 'border-amber-400' : 'border-slate-800'}`}
    >
      <header className="flex items-start justify-between gap-2">
        <div>
          <p className={`text-[11px] font-semibold uppercase tracking-wider ${text}`}>Charged to {rule.charges}</p>
          <h3 className="font-semibold leading-snug">{rule.title}</h3>
          <a
            href={rule.statute_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-xs text-slate-300 underline underline-offset-2 hover:text-slate-100"
          >
            {rule.statute}
          </a>
        </div>
        <span className={`shrink-0 rounded-sm bg-slate-800 px-2 py-1 font-mono text-sm font-semibold tabular-nums ${text}`} data-color={color}>
          +{rule.contribution.toFixed(2)} to {rule.charges}
        </span>
      </header>
      <p className="mt-2 text-sm text-slate-300">{rule.explanation}</p>
      {rule.basis === 'evidence' && (
        <p role="note" className="mt-1 rounded bg-amber-950/40 px-2 py-1 text-xs text-amber-200">
          {rule.basis_note ?? 'based on outside evidence, not measured from video'}
        </p>
      )}
      <ul className="mt-3 space-y-2">
        {evidence.map((f) => (
          <li key={f.id} className="rounded bg-slate-950/60 p-2 text-xs">
            <div className="flex items-center justify-between gap-2">
              <span className="font-mono text-slate-400">
                {f.id} · {f.type}
              </span>
              <StatusBadge status={f.status} />
            </div>
            <div className="mt-0.5 font-mono text-slate-300">{formatFields(f.value)}</div>
            {evidenceWindow(f.evidence) && <div className="mt-0.5 text-[11px] text-slate-500" data-testid="fact-window">{evidenceWindow(f.evidence)}</div>}
            {f.alternative && (
              <div className="mt-0.5 text-amber-300/90">
                {f.status === 'corrected' ? 'Previously' : 'Alternative'}:{' '}
                <span className="font-mono">{formatFields(f.alternative.value as Record<string, unknown>)}</span>
              </div>
            )}
            <div className="mt-1.5 flex items-center justify-between gap-2">
              <ConfidenceBar value={f.confidence} label={`Confidence of fact ${f.id}`} />
              <div className="flex gap-1.5">
                <button
                  onClick={() => onJump(f.t)}
                  className="rounded border border-slate-600 px-2 py-0.5 text-slate-200 hover:bg-slate-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400"
                >
                  Jump to moment
                </button>
                <button
                  onClick={() => onDispute(f)}
                  aria-label={`Dispute fact ${f.id}`}
                  className="rounded border border-amber-600/70 px-2 py-0.5 text-amber-300 hover:bg-amber-500/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400"
                >
                  Dispute
                </button>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </article>
  )
}
