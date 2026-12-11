import { pct } from '../lib/format'
import { fieldLabel, plainValue } from '../lib/plain'

const change = (v: Record<string, unknown>) =>
  Object.entries(v).map(([k, x]) => `${fieldLabel(k)}: ${plainValue(x)}`).join(', ')
import type { DisputeRecord } from '../types'

interface Props {
  disputes: DisputeRecord[]
  onReset: () => void
  busy: boolean
}

const splitText = (a: number | null) => (a === null ? 'insufficient' : `A ${pct(a)}% / B ${pct(1 - a)}%`)

export function DisputeLog({ disputes, onReset, busy }: Props) {
  return (
    <section aria-label="Dispute log" className="rounded-lg border border-slate-800 bg-slate-900">
      <header className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Dispute log</h2>
        <button
          onClick={onReset}
          disabled={busy}
          className="rounded border border-slate-600 px-3 py-1 text-xs hover:bg-slate-800 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400"
        >
          Reset demo
        </button>
      </header>
      {disputes.length === 0 ? (
        <p className="px-4 py-6 text-sm text-slate-400">
          No disputes yet. Think the machine got a fact wrong? Open a rule card and press Dispute: the verdict
          recomputes immediately, and nothing the video said is ever overwritten.
        </p>
      ) : (
        <ol className="divide-y divide-slate-800">
          {disputes.map((d) => (
            <li key={d.id} className="grid gap-1 px-4 py-3 text-sm md:grid-cols-[5rem_1fr_auto]">
              <span className="font-mono text-slate-400">#{d.id}</span>
              <div>
                <span className="text-xs">{change(d.old_value)} → {change(d.new_value)}</span>
                <div className="text-xs text-slate-400">
                  {plainValue(d.evidence_type)} ({pct(d.evidence_confidence)}%){d.note ? ` · “${d.note}”` : ''}
                </div>
              </div>
              <div className="text-right">
                <span className={`rounded-sm px-1.5 py-0.5 text-[10px] font-semibold uppercase ${d.outcome === 'flipped' ? 'bg-emerald-500/15 text-emerald-300' : 'bg-amber-500/15 text-amber-300'}`}>
                  {d.outcome}
                </span>
                <div className="mt-1 font-mono text-xs text-slate-300">{splitText(d.old_split)} → {splitText(d.new_split)}</div>
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
