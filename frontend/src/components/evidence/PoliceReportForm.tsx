import { useEffect, useState } from 'react'
import { btn } from '../../lib/ui'
import { api } from '../../api'
import type { Cr3Codes, PoliceReport, PoliceUnit, PrefillResult } from '../../types'

const field = 'w-full rounded-sm border border-slate-700 bg-slate-950 px-2 py-1 text-xs focus:border-amber-400 focus:outline-none'
const EMPTY: PoliceReport = { units: [{ unit: 1, vehicle: null, contributing: [], may_have_contributed: [] },
  { unit: 2, vehicle: null, contributing: [], may_have_contributed: [] }],
charges: [], narrative: '', diagram: '', weather: null, light: null, surface: null, crash_time: null }
const PERSONAL: [keyof PoliceUnit, string][] = [['driver_name', 'Driver name'], ['driver_dob', 'Date of birth'],
  ['driver_address', 'Address'], ['driver_license', 'DL/ID number'], ['plate', 'Plate (LP num.)']]

/** Set one dotted path ("units[0].contributing", "narrative") of the form to a suggested value. */
function setPath(form: PoliceReport, path: string, value: unknown): PoliceReport {
  const next = structuredClone(form)
  const m = path.match(/^units\[(\d+)\]\.(\w+)$/)
  if (m) {
    const i = Number(m[1])
    while (next.units.length <= i) next.units.push({ unit: next.units.length + 1, vehicle: null, contributing: [], may_have_contributed: [] })
    ;(next.units[i] as unknown as Record<string, unknown>)[m[2]] = value
    return next
  }
  const c = path.match(/^charges\[(\d+)\]$/)
  if (c) {
    next.charges[Number(c[1])] = value as PoliceReport['charges'][number]
    return next
  }
  ;(next as unknown as Record<string, unknown>)[path] = value
  return next
}

/** The police report (Texas CR-3 fields). Pre-fill only suggests: each field is used only when the user accepts it. */
export function PoliceReportForm({ caseId, itemId, initial, onSave, onCancel }: {
  caseId: string; itemId: string; initial: PoliceReport | null
  onSave: (r: PoliceReport) => void; onCancel: () => void
}) {
  const [form, setForm] = useState<PoliceReport>(initial ?? EMPTY)
  const [codes, setCodes] = useState<Cr3Codes | null>(null)
  const [prefill, setPrefill] = useState<PrefillResult | null>(null)
  const [reading, setReading] = useState(false)
  const [used, setUsed] = useState<Set<string>>(new Set())
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { api.cr3Codes().then(setCodes).catch(() => setCodes(null)) }, [])

  const unit = (i: number, patch: Partial<PoliceUnit>) =>
    setForm((f) => ({ ...f, units: f.units.map((u, k) => (k === i ? { ...u, ...patch } : u)) }))
  const codeList = (s: string) => s.split(/[\s,]+/).filter(Boolean).map(Number).filter((n) => Number.isInteger(n))
  const select = (label: string, key: 'weather' | 'light' | 'surface', list?: Record<string, string>) => (
    <label className="block text-xs">{label}
      <select aria-label={label} className={field} value={form[key] ?? ''}
              onChange={(e) => setForm({ ...form, [key]: e.target.value === '' ? null : Number(e.target.value) })}>
        <option value="">Not stated</option>
        {Object.entries(list ?? {}).map(([c, t]) => <option key={c} value={c}>{c} = {t}</option>)}
      </select>
    </label>
  )

  return (
    <form aria-label="Police report" className="space-y-3 rounded border border-slate-700 bg-slate-900 p-3 text-xs"
          onSubmit={(e) => { e.preventDefault(); onSave(form) }}>
      <p className="text-slate-400">
        Fields of the Texas Peace Officer&apos;s Crash Report (CR-3). Codes from the {codes?.source ?? 'CR-3 code sheet'}.
        Map each unit to vehicle A or B yourself.
      </p>
      <button type="button" className={`${btn('secondary', 'sm')}`} disabled={reading}
              onClick={() => { setReading(true); api.prefillEvidence(caseId, itemId).then(setPrefill).catch((e: unknown) => setError(String(e))).finally(() => setReading(false)) }}>
        {reading ? 'Reading the report…' : 'Pre-fill from the report'}
      </button>
      {prefill && (
        <div className="rounded bg-slate-950/60 p-2">
          <p className="text-amber-200">{prefill.note} Read from: {prefill.text_source.replace(/_/g, ' ')}.</p>
          <ul className="mt-1 space-y-1">
            {prefill.fields.map((f) => (
              <li key={f.path} aria-label={`Suggestion ${f.path}`} className="flex items-start justify-between gap-2">
                <span><span className="font-mono">{f.path}</span> = <span className="font-mono">{JSON.stringify(f.value)}</span>
                  <span className="block text-slate-500">from: “{f.snippet}”</span></span>
                <button type="button" disabled={used.has(f.path)} className={`${btn('secondary', 'sm')}`}
                        onClick={() => { setForm((x) => setPath(x, f.path, f.value)); setUsed((u) => new Set(u).add(f.path)) }}>
                  {used.has(f.path) ? 'Used' : 'Use'}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      {form.units.map((u, i) => (
        <fieldset key={u.unit} className="space-y-1 rounded border border-slate-800 p-2">
          <legend className="px-1 font-semibold">Unit {u.unit}</legend>
          <label className="block">Unit {u.unit} is vehicle
            <select aria-label={`Unit ${u.unit} is vehicle`} className={field} value={u.vehicle ?? ''}
                    onChange={(e) => unit(i, { vehicle: (e.target.value || null) as PoliceUnit['vehicle'] })}>
              <option value="">not mapped</option><option value="A">A (camera vehicle)</option><option value="B">B</option>
            </select>
          </label>
          <label className="block">Contributing factors (codes, item 38)
            <input aria-label={`Unit ${u.unit} contributing factors`} className={field} value={u.contributing.join(', ')}
                   onChange={(e) => unit(i, { contributing: codeList(e.target.value) })} />
          </label>
          {u.contributing.map((c) => <p key={c} className="text-slate-400">{c} = {codes?.factors[String(c)] ?? 'unknown code'}</p>)}
          <label className="block">May have contributed (codes)
            <input aria-label={`Unit ${u.unit} may have contributed`} className={field} value={u.may_have_contributed.join(', ')}
                   onChange={(e) => unit(i, { may_have_contributed: codeList(e.target.value) })} />
          </label>
          <details>
            <summary className="cursor-pointer text-slate-400">Personal data (redacted from exports by default)</summary>
            {PERSONAL.map(([k, label]) => (
              <label key={k} className="block">{label}
                <input aria-label={`Unit ${u.unit} ${label}`} className={field} value={(u[k] as string | null | undefined) ?? ''}
                       onChange={(e) => unit(i, { [k]: e.target.value || null })} />
              </label>
            ))}
          </details>
        </fieldset>
      ))}
      <button type="button" className="text-amber-300 underline" onClick={() => setForm({ ...form, units: [...form.units,
        { unit: form.units.length + 1, vehicle: null, contributing: [], may_have_contributed: [] }] })}>Add a unit</button>
      <fieldset className="space-y-1 rounded border border-slate-800 p-2">
        <legend className="px-1 font-semibold">Charges (citations)</legend>
        {form.charges.map((c, k) => (
          <div key={k} className="grid grid-cols-[4rem_1fr] gap-1">
            <input aria-label={`Charge ${k + 1} unit`} className={field} type="number" min={1} value={c.unit}
                   onChange={(e) => setForm({ ...form, charges: form.charges.map((x, j) => (j === k ? { ...x, unit: Number(e.target.value) } : x)) })} />
            <input aria-label={`Charge ${k + 1} text (with the statute)`} className={field} value={c.charge}
                   onChange={(e) => setForm({ ...form, charges: form.charges.map((x, j) => (j === k ? { ...x, charge: e.target.value } : x)) })} />
          </div>
        ))}
        <button type="button" className="text-amber-300 underline"
                onClick={() => setForm({ ...form, charges: [...form.charges, { unit: 1, charge: '' }] })}>Add a charge</button>
        <p className="text-slate-500">A citation is not a civil fault finding.</p>
      </fieldset>
      <div className="grid grid-cols-3 gap-2">
        {select('Weather', 'weather', codes?.weather)}
        {select('Light', 'light', codes?.light)}
        {select('Surface', 'surface', codes?.surface)}
      </div>
      <label className="block">Crash date and time
        <input aria-label="Crash date and time" type="datetime-local" className={field} value={form.crash_time?.slice(0, 16) ?? ''}
               onChange={(e) => setForm({ ...form, crash_time: e.target.value ? `${e.target.value}:00` : null })} />
      </label>
      <label className="block">Investigator&apos;s narrative
        <textarea aria-label="Investigator's narrative" className={field} rows={3} value={form.narrative}
                  onChange={(e) => setForm({ ...form, narrative: e.target.value })} />
      </label>
      <label className="block">Field diagram (describe it)
        <textarea aria-label="Field diagram" className={field} rows={2} value={form.diagram}
                  onChange={(e) => setForm({ ...form, diagram: e.target.value })} />
      </label>
      {error && <p role="alert" className="text-red-300">{error}</p>}
      <div className="flex gap-2">
        <button type="submit" className={btn('primary')}>Save report</button>
        <button type="button" onClick={onCancel} className={`${btn('secondary', 'sm')}`}>Cancel</button>
      </div>
    </form>
  )
}
