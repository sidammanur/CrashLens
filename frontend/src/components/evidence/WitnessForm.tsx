import { useState } from 'react'

const ACTIONS = [['turned_left', 'turned left'], ['ran_red_light', 'ran a red light'], ['ran_stop_sign', 'ran a stop sign'],
  ['speeding', 'was speeding'], ['changed_lanes', 'changed lanes'], ['crossed_centre_line', 'crossed the centre line'],
  ['followed_too_closely', 'followed too closely'], ['had_green', 'had a green light'], ['had_red', 'had a red light'], ['other', 'other']] as const
type Obs = { vehicle: 'A' | 'B'; action: (typeof ACTIONS)[number][0]; detail: string }
const field = 'w-full rounded-sm border border-slate-700 bg-slate-950 px-2 py-1 text-xs'

/** A witness statement: where they were, what they saw, and which vehicle did what. The full text is the item's. */
export function WitnessForm({ initial, onSave, onCancel }: {
  initial: { where: string; saw: string; observations: Obs[]; name?: string | null } | null
  onSave: (a: { where: string; saw: string; observations: Obs[]; name: string | null }) => void; onCancel: () => void
}) {
  const [where, setWhere] = useState(initial?.where ?? '')
  const [saw, setSaw] = useState(initial?.saw ?? '')
  const [name, setName] = useState(initial?.name ?? '')
  const [obs, setObs] = useState<Obs[]>(initial?.observations ?? [])
  return (
    <form aria-label="Witness statement" className="space-y-2 rounded border border-slate-700 bg-slate-900 p-3 text-xs"
          onSubmit={(e) => { e.preventDefault(); onSave({ where, saw, observations: obs, name: name || null }) }}>
      <label className="block">Where the witness was<input aria-label="Where the witness was" className={field} value={where} onChange={(e) => setWhere(e.target.value)} required /></label>
      <label className="block">What they saw<textarea aria-label="What they saw" className={field} rows={3} value={saw} onChange={(e) => setSaw(e.target.value)} /></label>
      {obs.map((o, k) => (
        <div key={k} className="grid grid-cols-[5rem_1fr_auto] gap-1">
          <select aria-label={`Observation ${k + 1} vehicle`} className={field} value={o.vehicle}
                  onChange={(e) => setObs(obs.map((x, j) => (j === k ? { ...x, vehicle: e.target.value as 'A' | 'B' } : x)))}>
            <option value="A">A</option><option value="B">B</option>
          </select>
          <select aria-label={`Observation ${k + 1} action`} className={field} value={o.action}
                  onChange={(e) => setObs(obs.map((x, j) => (j === k ? { ...x, action: e.target.value as Obs['action'] } : x)))}>
            {ACTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
          <button type="button" className="text-red-300" onClick={() => setObs(obs.filter((_, j) => j !== k))}>remove</button>
        </div>
      ))}
      <button type="button" className="text-amber-300 underline" onClick={() => setObs([...obs, { vehicle: 'B', action: 'turned_left', detail: '' }])}>Add what a vehicle did</button>
      <label className="block">Witness name (personal data, redacted from exports by default)
        <input aria-label="Witness name" className={field} value={name} onChange={(e) => setName(e.target.value)} /></label>
      <div className="flex gap-2">
        <button type="submit" className="rounded bg-amber-400 px-3 py-1 font-semibold text-slate-950">Save statement</button>
        <button type="button" onClick={onCancel} className="rounded border border-slate-600 px-3 py-1">Cancel</button>
      </div>
    </form>
  )
}
