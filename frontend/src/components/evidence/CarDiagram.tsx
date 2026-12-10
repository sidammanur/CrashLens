export type DamageZone = 'front_left' | 'front' | 'front_right' | 'right_side' | 'rear_right' | 'rear' | 'rear_left' | 'left_side'

/** Top-down car, front up: eight zones to click (corners and sides). */
const ZONES: { id: DamageZone; x: number; y: number; w: number; h: number }[] = [
  { id: 'front_left', x: 10, y: 10, w: 30, h: 40 }, { id: 'front', x: 40, y: 10, w: 40, h: 40 },
  { id: 'front_right', x: 80, y: 10, w: 30, h: 40 }, { id: 'left_side', x: 10, y: 50, w: 30, h: 100 },
  { id: 'right_side', x: 80, y: 50, w: 30, h: 100 }, { id: 'rear_left', x: 10, y: 150, w: 30, h: 40 },
  { id: 'rear', x: 40, y: 150, w: 40, h: 40 }, { id: 'rear_right', x: 80, y: 150, w: 30, h: 40 },
]
const label = (z: DamageZone) => z.replace('_', ' ').replace('side', 'side').replace('left side', 'left side')

export function CarDiagram({ value, onPick }: { value: DamageZone | null; onPick: (z: DamageZone) => void }) {
  return (
    <svg viewBox="0 0 120 200" className="h-48 w-28" role="group" aria-label="Car seen from above, front at the top">
      <rect x="20" y="15" width="80" height="170" rx="18" fill="#1e293b" stroke="#64748b" />
      <rect x="32" y="45" width="56" height="30" rx="4" fill="#334155" />
      {ZONES.map((z) => (
        <rect key={z.id} x={z.x} y={z.y} width={z.w} height={z.h} role="button" tabIndex={0}
              aria-label={`Damage zone ${label(z.id)}`} aria-pressed={value === z.id}
              fill={value === z.id ? 'rgba(251,191,36,0.55)' : 'rgba(148,163,184,0.08)'} stroke="rgba(148,163,184,0.35)"
              className="cursor-pointer hover:fill-amber-400/30"
              onClick={() => onPick(z.id)} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') onPick(z.id) }} />
      ))}
    </svg>
  )
}
