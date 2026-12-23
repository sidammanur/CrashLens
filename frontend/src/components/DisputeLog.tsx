import { pct } from '../lib/format'
import { btn } from '../lib/ui'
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
    <section aria-label="Dispute log" className="rounded-lg border border-line bg-panel">
      <header className="flex items-center justify-between border-b border-line px-4 py-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-ink2">Dispute log</h2>
        <button
          onClick={onReset}
          disabled={busy}
          className={`${btn('secondary', 'sm')}`}
        >
          {busy ? 'Resetting…' : 'Reset demo'}
        </button>
      </header>
      {disputes.length === 0 ? (
        <p className="px-4 py-6 text-sm text-ink2">
          No disputes yet. If a fact is wrong, press Dispute beside it: the verdict is recomputed from your value, and what
          the video measured is kept alongside it.
        </p>
      ) : (
        <ol className="divide-y divide-line">
          {disputes.map((d) => (
            <li key={d.id} className="grid gap-1 px-4 py-3 text-sm md:grid-cols-[5rem_1fr_auto]">
              <span className="font-mono text-ink2">#{d.id}</span>
              <div>
                <span className="text-xs">{change(d.old_value)} → {change(d.new_value)}</span>
                <div className="text-xs text-ink2">
                  {plainValue(d.evidence_type)} ({pct(d.evidence_confidence)}%){d.note ? `, “${d.note}”` : ''}
                </div>
              </div>
              <div className="text-right">
                <span className={`rounded-sm px-2 py-1 text-xs font-semibold uppercase ${d.outcome === 'flipped' ? 'bg-ink2/15 text-ink2' : 'bg-panel text-accent-text'}`}>
                  {d.outcome}
                </span>
                <div className="mt-1 font-mono text-xs text-ink2">{splitText(d.old_split)} → {splitText(d.new_split)}</div>
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
