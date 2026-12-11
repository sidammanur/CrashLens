import type { Verdict } from '../../types'
import { FACT_LABEL, plainText, RULE_TITLE } from '../../lib/plain'

const label = (type: string) => FACT_LABEL[type] ?? plainText(type)

const pct = (x: number) => `${Math.round(100 * x)}%`
const splitText = (s: { A: number; B: number } | null | undefined, status?: string) =>
  s ? `A ${pct(s.A)} · B ${pct(s.B)}` : (status ?? 'no split').replace(/_/g, ' ')

/** What the outside evidence changed (video alone vs with it), where it disagrees with the video (both values; the
 * video's stands unless disputed with that evidence) and where it agrees. */
export function EvidenceNotes({ verdict, onDisputeWith }: {
  verdict: Pick<Verdict, 'split' | 'video_only' | 'conflicts' | 'corroborations' | 'fired_rules'>
  onDisputeWith?: (factId: string, evidenceId: string) => void
}) {
  const conflicts = verdict.conflicts ?? []
  const agrees = verdict.corroborations ?? []
  const fromEvidence = verdict.fired_rules.filter((r) => r.basis === 'evidence')
  const ruleTitle = (id: string) => (verdict.fired_rules.find((r) => r.rule_id === id)?.title ?? RULE_TITLE[id] ?? plainText(id)).toLowerCase()
  if (!verdict.video_only && conflicts.length === 0 && agrees.length === 0) return null
  return (
    <section aria-label="Outside evidence" className="space-y-2 rounded-lg border border-slate-800 bg-slate-900 p-3 text-sm">
      <h3 className="font-semibold">Outside evidence</h3>
      {verdict.video_only && (
        <div className="rounded bg-slate-950/60 p-2">
          <p>Video alone: {splitText(verdict.video_only.split, verdict.video_only.status)}</p>
          <p className="font-medium text-amber-200">With the evidence: {splitText(verdict.split)}</p>
          {fromEvidence.length > 0 && (
            <ul className="mt-1 list-disc pl-5 text-xs text-slate-300">
              {fromEvidence.map((r) => <li key={`${r.rule_id}-${r.charges}`}>{r.title} ({r.charges}): {plainText(r.basis_note ?? '')}</li>)}
            </ul>
          )}
        </div>
      )}
      {conflicts.length > 0 && (
        <ul className="space-y-1.5">
          {conflicts.map((c, k) => (
            <li key={k} aria-label={`Conflict about ${label(c.fact_type)}, driver ${c.driver}`} className="rounded border border-red-900/60 bg-red-950/30 p-2 text-xs">
              <p className="font-medium text-red-200">Conflict about {label(c.fact_type)} (driver {c.driver})</p>
              <p>The {plainText(c.source)} says {plainText(c.evidence_value)} (evidence {c.evidence_id})</p>
              <p>The video measured {plainText(c.video_value)}</p>
              {c.hint && <p className="text-amber-200">{plainText(c.hint)}</p>}
              <p className="text-slate-400">The video&apos;s value stands unless you dispute it with this evidence.</p>
              {c.video_fact && onDisputeWith && (
                <button type="button" onClick={() => onDisputeWith(c.video_fact!, c.evidence_id)}
                        className="mt-1 rounded border border-slate-600 px-2 py-0.5 hover:bg-slate-800">
                  Dispute the video&apos;s value with {c.evidence_id}
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
      {agrees.length > 0 && (
        <ul className="text-xs text-emerald-300">
          {agrees.map((a, k) => (
            <li key={k}>The {plainText(a.source)} agrees: {a.rule_id ? ruleTitle(a.rule_id) : label(a.fact_type)} (driver {a.driver}), evidence {a.evidence_id}</li>
          ))}
        </ul>
      )}
    </section>
  )
}
