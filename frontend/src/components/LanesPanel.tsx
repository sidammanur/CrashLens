import { useState } from 'react'
import type { LaneSuggestion } from '../types'
import { btn, input } from '../lib/ui'

const COUNTS = [1, 2, 3, 4]

/** Calibration: lanes in the user's direction, suggested from the lane paint (crashlens/pipeline/lanecount.py). The
 * user confirms it; an uncertain suggestion is a lower bound and says so. */
export function LanesField({ value, suggestion, onChange }: { value: number; suggestion: LaneSuggestion | null; onChange: (n: number) => void }) {
  return (
    <label className="block space-y-1">
      <span className="text-ink2">Lanes in your direction</span>
      <select aria-label="Lanes in your direction" className={input} value={value} onChange={(e) => onChange(Number(e.target.value))}>
        {COUNTS.map((n) => <option key={n} value={n}>{n}{suggestion?.suggested === n ? ' (suggested)' : ''}</option>)}
      </select>
      {suggestion && (
        <span className={`block text-xs ${suggestion.certain ? 'text-ink3' : 'text-accent-text'}`}>{suggestion.reason}</span>
      )}
      <span className="block text-xs text-ink3">Sets the road's width and where its center line is in the replay.</span>
    </label>
  )
}

/** Results: correct the lanes each way. Like a dispute: recorded, and only the reconstruction, facts and verdict re-run
 * from the saved detections and calibration. */
export function LanesPanel({ current, busy, onRerun }: { current: number; busy: boolean; onRerun: (n: number) => void }) {
  const [value, setValue] = useState(current)
  return (
    <section aria-label="Lanes" className="rounded-xl border border-line bg-panel p-6">
      <h3 className="text-base font-semibold text-ink">Lanes each way</h3>
      <label className="mt-4 block max-w-sm space-y-1">
        <span className="text-sm font-medium">Lanes in each direction</span>
        <select aria-label="Lanes each way" className={input} value={value} onChange={(e) => setValue(Number(e.target.value))} disabled={busy}>
          {COUNTS.map((n) => <option key={n} value={n}>{n}</option>)}
        </select>
      </label>
      <p className="mt-2 text-xs text-ink3">
        Sets the road's width and where its center line is. Changing it re-runs the reconstruction, facts and verdict from
        the saved detections and calibration (no re-detection), and is recorded with the verdict before and after.
      </p>
      <button type="button" className={`${btn('primary')} mt-4`} disabled={busy || value === current} onClick={() => onRerun(value)}>
        {busy ? 'Re-running…' : 'Re-run with this many lanes'}
      </button>
    </section>
  )
}
