import { useState } from 'react'
import { LOCATION_LABEL } from '../lib/format'
import { btn, input } from '../lib/ui'

interface VerdictSummary { status: string; split: { A: number; B: number } | null }
export interface Correction {
  kind: 'location_type' | 'lanes_per_dir'
  old: string | number
  new: string | number
  at: string
  label: string
  before: VerdictSummary | null
  after: VerdictSummary | null
}

/** Correct the case's location type (it sets the road and which rules can apply). Like a dispute: recorded, and only
 * the reconstruction, facts and verdict re-run from the saved detections. */
export function LocationPanel({ current, busy, onRerun }: { current: string; busy: boolean; onRerun: (location: string) => void }) {
  const [value, setValue] = useState(current)
  return (
    <section aria-label="Where it happened" className="rounded-xl border border-slate-800 bg-slate-900 p-6">
      <h3 className="text-base font-semibold text-slate-100">Where it happened</h3>
      <label className="mt-4 block max-w-sm space-y-1">
        <span className="text-sm font-medium">Location type</span>
        <select aria-label="Location type" className={input} value={value} onChange={(e) => setValue(e.target.value)} disabled={busy}>
          {Object.entries(LOCATION_LABEL).map(([v, label]) => <option key={v} value={v}>{label}</option>)}
        </select>
      </label>
      <p className="mt-2 text-xs text-slate-500">
        Sets the road layout and which rules can apply. Changing it re-runs the reconstruction, facts and verdict from the
        saved detections and calibration (no re-detection), and is recorded with the verdict before and after.
      </p>
      <button type="button" className={`${btn('primary')} mt-4`} disabled={busy || value === current} onClick={() => onRerun(value)}>
        {busy ? 'Re-running…' : 'Re-run with this location'}
      </button>
    </section>
  )
}

const verdictText = (v: VerdictSummary | null) =>
  !v ? 'not available' : v.split ? `A ${Math.round(v.split.A * 100)}% · B ${Math.round(v.split.B * 100)}%` : 'no split (insufficient evidence)'

/** The user's corrections to the case, oldest first, each with the verdict before and after. */
export function CorrectionsLog({ corrections }: { corrections: readonly Correction[] }) {
  if (corrections.length === 0) return null
  return (
    <section aria-label="Corrections" className="rounded-xl border border-slate-800 bg-slate-900">
      <h3 className="border-b border-slate-800 px-6 py-3 font-mono text-xs uppercase tracking-[0.14em] text-slate-500">Corrections</h3>
      <ol className="divide-y divide-slate-800">
        {corrections.map((c) => (
          <li key={c.at} className="px-6 py-4 text-sm">
            <p className="font-medium text-slate-100">{c.label}</p>
            <p className="mt-1 font-mono text-xs text-slate-500">{c.at}</p>
            <p className="mt-2 font-mono text-xs text-slate-300">Before: {verdictText(c.before)} → After: {verdictText(c.after)}</p>
          </li>
        ))}
      </ol>
    </section>
  )
}
