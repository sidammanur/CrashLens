import { plainWindow } from '../lib/format'
import { FACT_LABEL, factSentence, plainText } from '../lib/plain'
import type { Fact } from '../types'
import { ConfidenceBar } from './ConfidenceBar'
import { StatusBadge } from './StatusBadge'

/** Facts from the video (or a user's correction of one); the rest come from outside evidence. */
const fromVideo = (f: Fact) => ['video', 'dispute', 'user_claim'].includes(f.source)
const SOURCE: Record<string, string> = { police_report: 'police report', photo: 'photo', witness: 'witness' }
const about = (f: Fact) => `${FACT_LABEL[f.type] ?? 'this fact'}, driver ${f.actor}`

interface Props {
  facts: Fact[]
  onJump: (t: number) => void
  onDispute: (fact: Fact) => void
}

/** What was measured, in sentences. The raw values are in Technical details. */
export function FactsTable({ facts, onJump, onDispute }: Props) {
  return (
    <section aria-label="Facts" className="rounded-lg border border-slate-800 bg-slate-900">
      <h2 className="border-b border-slate-800 px-4 py-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
        What the evidence shows
      </h2>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-xs uppercase tracking-wide text-slate-500">
            <tr>
              {['Driver', 'What was measured', 'How sure', 'Status', ''].map((h) => (
                <th key={h} scope="col" className="px-4 py-2 font-medium">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {facts.map((f) => (
              <tr key={f.id} className="border-t border-slate-800 align-top">
                <td className={`px-4 py-2 font-semibold ${f.actor === 'A' ? 'text-driverA' : 'text-driverB'}`}>{f.actor}</td>
                <td className="px-4 py-2 text-slate-200">
                  {factSentence(f)}
                  {plainWindow(f.evidence) && <div className="mt-0.5 text-[11px] text-slate-500" data-testid="fact-window">{plainWindow(f.evidence)}</div>}
                  {!fromVideo(f) && (
                    <div className="mt-0.5 text-[11px] text-amber-300">
                      {plainText(String(f.evidence.label ?? 'based on outside evidence, not measured from video'))}
                      {f.evidence.evidence_id ? ` (evidence ${String(f.evidence.evidence_id)})` : ''}
                    </div>
                  )}
                  {f.alternative && (
                    <div className="text-amber-300/90">
                      {f.status === 'corrected' ? 'Was' : 'Claimed'}: {factSentence({ ...f, value: f.alternative.value as Record<string, unknown> })}
                    </div>
                  )}
                </td>
                <td className="px-4 py-2"><ConfidenceBar value={f.confidence} label={`How sure: ${about(f)}`} /></td>
                <td className="px-4 py-2">
                  <StatusBadge status={f.status} />
                  {f.status === 'measured' && <span className="text-xs text-slate-500">{fromVideo(f) ? 'measured' : SOURCE[f.source] ?? 'outside evidence'}</span>}
                </td>
                <td className="whitespace-nowrap px-4 py-2 text-right text-xs">
                  <button onClick={() => onJump(f.t)} aria-label={`Jump to ${about(f)}`} className="mr-1.5 rounded border border-slate-600 px-2 py-0.5 hover:bg-slate-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400">
                    {f.t.toFixed(1)} s
                  </button>
                  <button onClick={() => onDispute(f)} aria-label={`Dispute ${about(f)} in table`} className="rounded border border-amber-600/70 px-2 py-0.5 text-amber-300 hover:bg-amber-500/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400">
                    Dispute
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
