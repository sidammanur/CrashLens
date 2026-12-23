import type { OtherTypeSuggestion, VehicleTypeInfo } from '../types'

export type TypeSource = 'suggested' | 'user'

interface Props {
  types: VehicleTypeInfo[]
  suggestion: OtherTypeSuggestion | null
  value: string
  source: TypeSource
  onChange: (type: string, source: TypeSource) => void
}

/** B's vehicle type, in the lane step's look (a dashed lane rule above, one row per choice like "The lines are"):
 * the guess is chosen to start with; picking another, or "That's right", makes the type the user's. */
export function OtherTypePicker({ types, suggestion, value, source, onChange }: Props) {
  const list = types.length ? types : [{ id: value, label: value }]
  return (
    <div className="lane-rule space-y-2 pt-5 text-[15px]">
      <fieldset role="radiogroup" aria-label="What kind of car is it?">
        <legend className="mb-1 font-medium text-ink">What kind of car is it?</legend>
        {list.map((t) => (
          <label key={t.id} className="flex min-h-[40px] items-center gap-3 text-ink">
            <input type="radio" name="other-type" value={t.id} checked={value === t.id} className="accent-accent"
                   onChange={() => onChange(t.id, 'user')} />
            {t.label}
          </label>
        ))}
      </fieldset>
      {source === 'user' ? (
        <p className="text-ink2">Confirmed by you. Sets B&apos;s size and 3D model.</p>
      ) : (
        <div className="space-y-2">
          <p className="text-ink2">Our guess{suggestion ? `, from how it was detected (a ${suggestion.cls})` : ''}. It sets B&apos;s size.</p>
          <button type="button" onClick={() => onChange(value, 'user')}
                  className="min-h-[44px] rounded border border-line3 px-4 text-ink hover:border-ink2">
            That&apos;s right
          </button>
        </div>
      )}
    </div>
  )
}
