import { useEffect, useRef, useState } from 'react'
import { btn } from '../lib/ui'
import { plainWindow } from '../lib/format'
import { factSentence, FACT_LABEL, plainText } from '../lib/plain'
import type { Fact, FiredRule } from '../types'
import { ConfidenceBar } from './ConfidenceBar'
import { StatusBadge } from './StatusBadge'

interface Props {
  index: number
  rule: FiredRule
  facts: Fact[]
  onJump: (t: number) => void
  onDispute: (fact: Fact) => void
}

export function RuleCard({ index, rule, facts, onJump, onDispute }: Props) {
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
      className={`grid grid-cols-[40px_minmax(0,1fr)] gap-x-4 border-b py-6 sm:grid-cols-[48px_minmax(0,1fr)_auto] ${flash ? 'border-accent' : 'border-slate-800'}`}
    >
      <span className="font-mono text-sm text-slate-500">{String(index).padStart(2, '0')}</span>
      <header className="min-w-0">
        <p className="flex flex-wrap items-center gap-3">
          <span className={`rounded-sm px-2 py-0.5 font-mono text-xs text-white ${rule.charges === 'A' ? 'bg-driverA' : 'bg-driverB'}`}>
            Charged to {rule.charges}
          </span>
          <a href={rule.statute_url} target="_blank" rel="noopener noreferrer"
             className="font-mono text-xs text-slate-500 underline-offset-4 hover:text-slate-100 hover:underline">
            {rule.statute}
          </a>
        </p>
        <h3 className="mt-2 font-serif text-2xl font-normal leading-snug text-slate-100">{rule.title}</h3>
      </header>
      <span className={`col-start-2 mt-2 font-mono text-sm tabular-nums sm:col-start-3 sm:mt-0 ${text}`} data-color={color}>
        +{rule.contribution.toFixed(2)} to {rule.charges}
      </span>
      <div className="col-start-2 sm:col-span-2">
      <p className="mt-2 text-sm text-slate-300">{rule.explanation}</p>
      {rule.basis === 'evidence' && (
        <p role="note" className="mt-1 rounded bg-warn-soft px-2 py-1 text-xs text-warn-ink">
          {rule.basis_note ? plainText(rule.basis_note) : 'based on outside evidence, not measured from video'}
        </p>
      )}
      <ul className="mt-3 space-y-2">
        {evidence.map((f) => (
          <li key={f.id} className="rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs">
            <div className="flex items-start justify-between gap-2">
              <p className="text-sm text-slate-200">{factSentence(f)}</p>
              <StatusBadge status={f.status} />
            </div>
            {plainWindow(f.evidence) && <div className="mt-1 text-xs text-slate-500" data-testid="fact-window">{plainWindow(f.evidence)}</div>}
            {f.alternative && (
              <div className="mt-1 text-warn-ink">
                {f.status === 'corrected' ? 'Previously' : 'Alternative'}:{' '}
                {factSentence({ ...f, value: f.alternative.value as Record<string, unknown> })}
              </div>
            )}
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
              <ConfidenceBar value={f.confidence} label={`How sure: ${FACT_LABEL[f.type] ?? 'this fact'}`} />
              <div className="flex gap-2">
                <button
                  onClick={() => onJump(f.t)}
                  className={`${btn('secondary', 'sm')}`}
                >
                  Jump to moment
                </button>
                <button
                  onClick={() => onDispute(f)}
                  aria-label={`Dispute ${FACT_LABEL[f.type] ?? 'this fact'} (driver ${f.actor})`}
                  className={`${btn('secondary', 'sm')} border-accent-line text-accent hover:bg-accent-soft`}
                >
                  Dispute
                </button>
              </div>
            </div>
          </li>
        ))}
      </ul>
      </div>
    </article>
  )
}
