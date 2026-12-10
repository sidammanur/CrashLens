import { useState } from 'react'
import { CarDiagram, type DamageZone } from './CarDiagram'

type Tag =
  | { tag: 'damage'; vehicle: 'A' | 'B'; zone: DamageZone }
  | { tag: 'sign'; sign: 'stop_sign' | 'yield_sign' | 'signal_left_arrow' | 'left_turn_yield_on_green' | 'speed_limit'; governs: 'A' | 'B'; speed_mph?: number }
  | { tag: 'road'; condition: 'wet' | 'dry' | 'construction' | 'debris' }

const field = 'rounded-sm border border-slate-700 bg-slate-950 px-2 py-1 text-xs'
const SIGNS = [['stop_sign', 'Stop sign'], ['yield_sign', 'Yield sign'], ['signal_left_arrow', 'Signal with a left-turn arrow'],
  ['left_turn_yield_on_green', '"Left turn yield on green" sign'], ['speed_limit', 'Posted speed limit']] as const

/** Structured tags for a photo, entered by the user (no automatic interpretation): damage (clicked on the car
 * diagram), signs and signals and which approach they govern, and the road's condition. */
export function PhotoAnnotator({ initial, onSave, onCancel }: {
  initial: { tags: Tag[] } | null; onSave: (a: { tags: Tag[] }) => void; onCancel: () => void
}) {
  const [tags, setTags] = useState<Tag[]>(initial?.tags ?? [])
  const [vehicle, setVehicle] = useState<'A' | 'B'>('A')
  const [zone, setZone] = useState<DamageZone | null>(null)
  const [sign, setSign] = useState<(typeof SIGNS)[number][0]>('stop_sign')
  const [governs, setGoverns] = useState<'A' | 'B'>('B')
  const [speed, setSpeed] = useState('')
  const [road, setRoad] = useState<'wet' | 'dry' | 'construction' | 'debris'>('wet')
  const describe = (t: Tag) => t.tag === 'damage' ? `Damage: ${t.vehicle}, ${t.zone.replace('_', ' ')}`
    : t.tag === 'sign' ? `Sign: ${SIGNS.find((s) => s[0] === t.sign)?.[1]}${t.speed_mph ? ` ${t.speed_mph} mph` : ''}, governs ${t.governs}`
    : `Road: ${t.condition}`
  return (
    <div aria-label="Photo tags" className="space-y-2 rounded border border-slate-700 bg-slate-900 p-3 text-xs">
      <ul>{tags.map((t, k) => (
        <li key={k} className="flex justify-between">{describe(t)}
          <button type="button" className="text-red-300" onClick={() => setTags(tags.filter((_, j) => j !== k))}>remove</button></li>
      ))}</ul>
      <fieldset className="flex gap-3 rounded border border-slate-800 p-2">
        <legend>Damage</legend>
        <CarDiagram value={zone} onPick={setZone} />
        <div className="space-y-1">
          <select aria-label="Damaged vehicle" className={field} value={vehicle} onChange={(e) => setVehicle(e.target.value as 'A' | 'B')}>
            <option value="A">Vehicle A</option><option value="B">Vehicle B</option>
          </select>
          <button type="button" disabled={!zone} className="block rounded border border-slate-600 px-2 disabled:opacity-40"
                  onClick={() => zone && setTags([...tags, { tag: 'damage', vehicle, zone }])}>Add damage</button>
        </div>
      </fieldset>
      <fieldset className="space-y-1 rounded border border-slate-800 p-2">
        <legend>Sign or signal</legend>
        <select aria-label="What the photo shows" className={field} value={sign} onChange={(e) => setSign(e.target.value as typeof sign)}>
          {SIGNS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
        <select aria-label="Governs the approach of" className={field} value={governs} onChange={(e) => setGoverns(e.target.value as 'A' | 'B')}>
          <option value="A">Vehicle A&apos;s approach</option><option value="B">Vehicle B&apos;s approach</option>
        </select>
        {sign === 'speed_limit' && <input aria-label="Speed limit (mph)" className={field} type="number" value={speed} onChange={(e) => setSpeed(e.target.value)} />}
        <button type="button" disabled={sign === 'speed_limit' && !speed} className="block rounded border border-slate-600 px-2 disabled:opacity-40"
                onClick={() => setTags([...tags, { tag: 'sign', sign, governs, ...(sign === 'speed_limit' ? { speed_mph: Number(speed) } : {}) }])}>Add sign</button>
      </fieldset>
      <fieldset className="space-y-1 rounded border border-slate-800 p-2">
        <legend>Road condition</legend>
        <select aria-label="Road condition" className={field} value={road} onChange={(e) => setRoad(e.target.value as typeof road)}>
          <option value="wet">Wet</option><option value="dry">Dry</option><option value="construction">Construction</option><option value="debris">Debris</option>
        </select>
        <button type="button" className="block rounded border border-slate-600 px-2" onClick={() => setTags([...tags, { tag: 'road', condition: road }])}>Add road condition</button>
      </fieldset>
      <div className="flex gap-2">
        <button type="button" disabled={tags.length === 0} onClick={() => onSave({ tags })}
                className="rounded bg-amber-400 px-3 py-1 font-semibold text-slate-950 disabled:opacity-40">Save tags</button>
        <button type="button" onClick={onCancel} className="rounded border border-slate-600 px-3 py-1">Cancel</button>
      </div>
    </div>
  )
}
