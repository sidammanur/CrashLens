import { plainWindow } from '../lib/format'
import { btn } from '../lib/ui'
import { FACT_LABEL, factSentence, inferredNote, isInferred, plainText } from '../lib/plain'
import type { Fact } from '../types'
import { ConfidenceBar } from './ConfidenceBar'
import { SampleBadges } from './SampleBadges'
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
    <section aria-label="Facts" className="rounded-lg border border-slate-800 bg-slate-900 shadow-hair">
      <div>
        {/* below md each fact stacks (letter beside the sentence, details under it); a table from md up */}
        <table className="block w-full text-left text-sm md:table">
          <thead className="hidden text-xs uppercase tracking-wide text-slate-500 md:table-header-group">
            <tr>
              {['Driver', 'What was measured', 'How sure', 'Status', ''].map((h) => (
                <th key={h} scope="col" className="px-4 py-3 font-semibold">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="block md:table-row-group">
            {facts.map((f) => (
              <tr key={f.id} className="grid grid-cols-[2rem_1fr] border-t border-slate-800 py-2 align-top first:border-t-0 md:table-row md:py-0 md:first:border-t">
                <td className={`row-span-4 px-4 py-2 font-semibold md:table-cell ${f.actor === 'A' ? 'text-driverA' : 'text-driverB'}`}>{f.actor}</td>
                <td className="px-4 py-2 text-slate-200 md:table-cell">
                  {factSentence(f)}
                  {isInferred(f)
                    ? <div className="mt-1 text-xs text-warn-ink" data-testid="fact-inferred">{inferredNote(f)}</div>
                    : plainWindow(f.evidence) && <div className="mt-1 text-xs text-slate-500" data-testid="fact-window">{plainWindow(f.evidence)}</div>}
                  <SampleBadges evidence={f.evidence} />
                  {!fromVideo(f) && (
                    <div className="mt-1 text-xs text-warn-ink">
                      {plainText(String(f.evidence.label ?? 'based on outside evidence, not measured from video'))}
                      {f.evidence.evidence_id ? ` (evidence ${String(f.evidence.evidence_id)})` : ''}
                    </div>
                  )}
                  {f.alternative && (
                    <div className="mt-1 text-warn-ink">
                      {f.status === 'corrected' ? 'Was' : 'Claimed'}: {factSentence({ ...f, value: f.alternative.value as Record<string, unknown> })}
                    </div>
                  )}
                </td>
                <td className="px-4 py-1 md:table-cell md:py-2"><ConfidenceBar value={f.confidence} label={`How sure: ${about(f)}`} /></td>
                <td className="px-4 py-1 md:table-cell md:py-2">
                  <StatusBadge status={f.status} />
                  {f.status === 'measured' && <span className="text-xs text-slate-500">{isInferred(f) ? 'inferred' : fromVideo(f) ? 'measured' : SOURCE[f.source] ?? 'outside evidence'}</span>}
                </td>
                <td className="whitespace-nowrap px-4 py-2 text-xs md:table-cell md:text-right">
                  <button onClick={() => onJump(f.t)} aria-label={`Jump to ${about(f)}`} className={`${btn('secondary', 'sm')} mr-2 font-mono`}>
                    {f.t.toFixed(1)} s
                  </button>
                  <button onClick={() => onDispute(f)} aria-label={`Dispute ${about(f)} in table`} className={`${btn('secondary', 'sm')} border-accent-line text-accent hover:bg-accent-soft`}>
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
