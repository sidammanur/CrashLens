import type { OtherTypeSuggestion, VehicleTypeInfo } from '../types'

export type TypeSource = 'suggested' | 'user'

interface Props {
  types: VehicleTypeInfo[]
  suggestion: OtherTypeSuggestion | null
  value: string
  source: TypeSource
  onChange: (type: string, source: TypeSource) => void
}

/** B's vehicle type on the tap screen: the suggestion (from its detector class and box shape) with the reason, a
 * dropdown to override it, and a button to confirm it as is. Either makes the type the user's. */
export function OtherTypePicker({ types, suggestion, value, source, onChange }: Props) {
  return (
    <div className="space-y-1 text-xs">
      <label className="block space-y-1">
        <span className="font-medium text-slate-200">Other vehicle&apos;s type</span>
        <select aria-label="Other vehicle's type" value={value}
                className="w-full rounded-sm border border-slate-700 bg-slate-900 px-2 py-1 text-sm focus:border-amber-400 focus:outline-none"
                onChange={(e) => onChange(e.target.value, 'user')}>
          {types.length === 0 && <option value={value}>{value}</option>}
          {types.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
        </select>
      </label>
      {source === 'user' ? (
        <p className="text-emerald-300">Confirmed by you. Sets B&apos;s size and 3D model.</p>
      ) : (
        <div className="flex flex-wrap items-center gap-2">
          <p className="text-slate-400">
            Suggested{suggestion ? `: ${suggestion.why}` : ''}. Check it: it sets B&apos;s size.
          </p>
          <button type="button" onClick={() => onChange(value, 'user')}
                  className="rounded-sm border border-slate-600 px-2 py-0.5 text-slate-200 hover:bg-slate-800">
            Confirm type
          </button>
        </div>
      )}
    </div>
  )
}
