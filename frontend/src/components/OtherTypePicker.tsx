import type { OtherTypeSuggestion, VehicleTypeInfo } from '../types'
import { btn } from '../lib/ui'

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
        <span className="font-medium text-ink">Other vehicle&apos;s type</span>
        <select aria-label="What kind of car is it?" value={value}
                className="w-full rounded-sm border border-line2 bg-panel px-2 py-1 text-sm focus:border-accent focus:outline-none"
                onChange={(e) => onChange(e.target.value, 'user')}>
          {types.length === 0 && <option value={value}>{value}</option>}
          {types.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
        </select>
      </label>
      {source === 'user' ? (
        <p className="text-ink2">Confirmed by you. Sets B&apos;s size and 3D model.</p>
      ) : (
        <div className="flex flex-wrap items-center gap-2">
          <p className="text-ink2">
            Suggested{suggestion ? ` (detected as a ${suggestion.cls})` : ''}. Check it: it sets B&apos;s size.
          </p>
          <button type="button" onClick={() => onChange(value, 'user')}
                  className={`${btn('secondary', 'sm')}`}>
            That's right
          </button>
        </div>
      )}
    </div>
  )
}
