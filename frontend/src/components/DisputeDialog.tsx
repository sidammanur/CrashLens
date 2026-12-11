import { useEffect, useId, useRef, useState } from 'react'
import { pct } from '../lib/format'
import { FACT_LABEL, factSentence, fieldLabel, plainError, plainValue } from '../lib/plain'
import type { DisputeRequest, EvidenceType, Fact, SignalState } from '../types'
import { ConfidenceBar } from './ConfidenceBar'
import { StatusBadge } from './StatusBadge'

const EVIDENCE: { id: EvidenceType; label: string; confidence: number }[] = [
  { id: 'second_video', label: 'Second video', confidence: 0.9 },
  { id: 'police_report', label: 'Police report', confidence: 0.75 },
  { id: 'photo', label: 'Photo', confidence: 0.7 },
  { id: 'witness', label: 'Witness', confidence: 0.6 },
  { id: 'user_word', label: 'My word only', confidence: 0.3 },
]
const SIGNAL_STATES: SignalState[] = ['red', 'yellow', 'green', 'green_arrow', 'unknown']
const FOCUSABLE = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'

interface Props {
  fact: Fact
  onClose: () => void
  onSubmit: (req: DisputeRequest) => Promise<void>
  /** Disputing with an attached evidence item: its type is preselected and its hash recorded with the dispute. */
  withEvidence?: { type: EvidenceType; sha256: string; id: string }
}

type Draft = Record<string, unknown>

function Editor({ name, value, draft, set }: { name: string; value: unknown; draft: Draft; set: (k: string, v: unknown) => void }) {
  const id = useId()
  const cur = draft[name]
  const label = <label htmlFor={id} className="mb-1 block text-xs font-medium text-slate-300">{fieldLabel(name)}</label>
  const field = 'w-full rounded border border-slate-600 bg-slate-950 px-2 py-1.5 font-mono text-sm focus:outline focus:outline-2 focus:outline-amber-400'
  if (typeof value === 'boolean')
    return (
      <div className="flex items-center gap-2">
        <input id={id} type="checkbox" checked={Boolean(cur)} onChange={(e) => set(name, e.target.checked)} className="h-4 w-4 accent-amber-400" />
        <label htmlFor={id} className="text-sm text-slate-200">{fieldLabel(name)}</label>
      </div>
    )
  if (typeof value === 'number')
    return (
      <div>
        {label}
        {/* Keep the raw text while typing ("", "-", "1."); it's parsed on submit. */}
        <input id={id} type="number" step="any" value={String(cur)} onChange={(e) => set(name, e.target.value)} className={field} />
      </div>
    )
  if (name === 'signal_state')
    return (
      <div>
        {label}
        <select id={id} value={String(cur)} onChange={(e) => set(name, e.target.value)} className={field}>
          {SIGNAL_STATES.map((s) => (
            <option key={s} value={s}>{plainValue(s)}</option>
          ))}
        </select>
      </div>
    )
  if (typeof value === 'string')
    return (
      <div>
        {label}
        <input id={id} value={String(cur)} onChange={(e) => set(name, e.target.value)} className={field} />
      </div>
    )
  return (
    <div>
      <span className="mb-1 block text-xs font-medium text-slate-300">{fieldLabel(name)}</span>
      <p className="text-xs text-slate-500">{plainValue(value)} (not editable)</p>
    </div>
  )
}

export function DisputeDialog({ fact, onClose, onSubmit, withEvidence }: Props) {
  const titleId = useId()
  const rootRef = useRef<HTMLDivElement>(null)
  const [draft, setDraft] = useState<Draft>({ ...fact.value })
  const [evidence, setEvidence] = useState<EvidenceType>(withEvidence?.type ?? 'user_word')
  const [note, setNote] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null
    rootRef.current?.querySelector<HTMLElement>('select, input')?.focus()
    return () => opener?.focus?.()
  }, [])

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape') {
      e.stopPropagation()
      onClose()
      return
    }
    if (e.key !== 'Tab' || !rootRef.current) return
    const items = [...rootRef.current.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((x) => !x.hasAttribute('disabled'))
    if (items.length === 0) return
    const first = items[0]
    const last = items[items.length - 1]
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault()
      last.focus()
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault()
      first.focus()
    }
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    const changed: Record<string, unknown> = {}
    for (const [k, raw] of Object.entries(draft)) {
      const orig = fact.value[k]
      if (typeof orig === 'object' && orig !== null) continue // not editable
      let v = raw
      if (typeof orig === 'number') {
        const s = String(raw).trim()
        if (s === '') continue // cleared field = unchanged
        v = Number(s)
        if (!Number.isFinite(v)) {
          setError(`${fieldLabel(k)} must be a number.`)
          return
        }
      }
      if (v !== orig) changed[k] = v
    }
    if (Object.keys(changed).length === 0) {
      setError('Change at least one value before submitting.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await onSubmit({ fact_id: fact.id, new_value: changed, evidence_type: evidence, ...(note.trim() ? { note: note.trim() } : {}),
        ...(withEvidence && evidence === withEvidence.type ? { evidence_sha256: withEvidence.sha256 } : {}) })
    } catch (err) {
      setError(plainError(err))
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div
        ref={rootRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        onKeyDown={onKeyDown}
        className="max-h-full w-full max-w-md overflow-y-auto rounded-lg border border-slate-700 bg-slate-900 p-5"
      >
        <h2 id={titleId} className="text-lg font-semibold">Dispute: {FACT_LABEL[fact.type] ?? 'this fact'}</h2>
        <div className="mt-2 rounded bg-slate-950 p-3 text-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-400">Driver {fact.actor} · at {fact.t.toFixed(1)} s in the clip</span>
            <StatusBadge status={fact.status} />
          </div>
          <div className="mt-1 text-slate-200">Currently: {factSentence(fact)}</div>
          <div className="mt-1.5"><ConfidenceBar value={fact.confidence} label="How sure, currently" /></div>
        </div>

        <form onSubmit={submit} className="mt-4 space-y-3">
          <fieldset className="space-y-3">
            <legend className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-400">What was it really?</legend>
            {Object.entries(fact.value).map(([k, v]) => (
              <Editor key={k} name={k} value={v} draft={draft} set={(key, val) => setDraft((d) => ({ ...d, [key]: val }))} />
            ))}
          </fieldset>
          <div>
            <label htmlFor="evidence-type" className="mb-1 block text-xs font-medium text-slate-300">Evidence you have</label>
            <select id="evidence-type" value={evidence} onChange={(e) => setEvidence(e.target.value as EvidenceType)} className="w-full rounded border border-slate-600 bg-slate-950 px-2 py-1.5 text-sm focus:outline focus:outline-2 focus:outline-amber-400">
              {EVIDENCE.map((x) => (
                <option key={x.id} value={x.id}>{x.label} ({pct(x.confidence)}% confidence)</option>
              ))}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Only evidence stronger than the original video measurement
              {fact.status === 'measured' ? ` (${pct(fact.confidence)}%)` : ''} overturns the fact; weaker evidence
              contests it and lowers its weight.
</p>
          </div>
          <div>
            <label htmlFor="dispute-note" className="mb-1 block text-xs font-medium text-slate-300">Note (optional)</label>
            <textarea id="dispute-note" rows={2} maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} className="w-full rounded border border-slate-600 bg-slate-950 px-2 py-1.5 text-sm focus:outline focus:outline-2 focus:outline-amber-400" />
          </div>
          {error && <p role="alert" className="rounded border border-red-800 bg-red-950/50 p-2 text-sm text-red-200">{error}</p>}
          <div className="flex justify-end gap-2 pt-1">
            <button type="button" onClick={onClose} className="rounded border border-slate-600 px-3 py-1.5 text-sm hover:bg-slate-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400">Cancel</button>
            <button type="submit" disabled={busy} className="rounded bg-amber-400 px-4 py-1.5 text-sm font-semibold text-slate-950 hover:bg-amber-300 disabled:opacity-60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white">
              {busy ? 'Recomputing…' : 'Submit dispute'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
