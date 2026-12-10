import { useState } from 'react'
import { normalizeType } from '../lib/vehicleTypes'
import type { TypeChange, VerdictSummary, VehicleTypeInfo } from '../types'

const labelOf = (types: VehicleTypeInfo[], id: string | null) =>
  id ? types.find((t) => t.id === normalizeType(id))?.label ?? id : 'unknown'

export interface TypeChangeBody { vehicle_type?: string; other_type?: string }

/** Change A's or B's vehicle type after the analysis: only the reconstruction, facts and verdict re-run. */
export function VehicleTypesPanel({ types, current, busy, onRerun }: {
  types: VehicleTypeInfo[]
  current: { A: string; B: string }
  busy: boolean
  onRerun: (body: TypeChangeBody) => void
}) {
  const [a, setA] = useState(normalizeType(current.A))
  const [b, setB] = useState(normalizeType(current.B))
  const changedA = a !== normalizeType(current.A)
  const changedB = b !== normalizeType(current.B)
  const select = (id: 'A' | 'B', value: string, set: (v: string) => void) => (
    <label className="block space-y-1">
      <span className="text-xs text-slate-400">Vehicle {id}</span>
      <select aria-label={`Vehicle ${id} type`} value={value} onChange={(e) => set(e.target.value)}
              className="w-full rounded-sm border border-slate-700 bg-slate-900 px-2 py-1 text-sm focus:border-amber-400 focus:outline-none">
        {!types.some((t) => t.id === value) && <option value={value}>{value}</option>}
        {types.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
      </select>
    </label>
  )
  return (
    <section aria-label="Vehicle types" className="space-y-2 rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h3 className="text-sm font-semibold">Vehicle types</h3>
      <div className="grid grid-cols-2 gap-2">
        {select('A', a, setA)}
        {select('B', b, setB)}
      </div>
      <p className="text-xs text-slate-400">
        A type sets the vehicle&apos;s size, camera-height prior (A) and braking. Changing it re-runs the
        reconstruction, facts and verdict from the saved detections and calibration (no re-detection).
      </p>
      <button type="button" disabled={busy || (!changedA && !changedB)}
              onClick={() => onRerun({ ...(changedA ? { vehicle_type: a } : {}), ...(changedB ? { other_type: b } : {}) })}
              className="rounded bg-amber-400 px-3 py-1.5 text-sm font-semibold text-slate-950 disabled:opacity-50">
        Re-run with these types
      </button>
    </section>
  )
}

function verdictText(v: VerdictSummary | null): string {
  if (!v) return 'no verdict (the analysis had failed)'
  if (v.status !== 'ok' || !v.split) return v.status.replace(/_/g, ' ')
  const pct = (x: number) => `${Math.round(100 * x)}%`
  return `A ${pct(v.split.A)} · B ${pct(v.split.B)}${v.confidence_level === 'low' ? ' (low confidence)' : ''}`
}

/** What the last vehicle-type change changed, and the verdict before and after it. */
export function TypeChangeSummary({ change, types }: { change: TypeChange; types: VehicleTypeInfo[] }) {
  const rows = (['A', 'B'] as const).filter((k) => change.changed[k][0] !== change.changed[k][1])
  return (
    <section aria-label="Vehicle type change" className="space-y-1 rounded-lg border border-amber-700/60 bg-amber-950/30 p-3 text-sm">
      <h3 className="font-semibold">Vehicle types changed</h3>
      {rows.map((k) => (
        <p key={k}>{k}: {labelOf(types, change.changed[k][0])} → {labelOf(types, change.changed[k][1])}</p>
      ))}
      <p>Before: {verdictText(change.before)}</p>
      <p>Now: {change.stage === 'done' ? verdictText(change.after) : 're-running…'}</p>
    </section>
  )
}
