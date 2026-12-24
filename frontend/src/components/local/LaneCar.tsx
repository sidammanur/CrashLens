import { CAR_W, carCentre } from '../../lib/laneCar'

/** The small car that rides the lane line (step bar, timelines). 34 x 16 px: white, two dark stripes. */
export function LaneCar({ pct, className = '' }: { pct: number; className?: string }) {
  return (
    <svg aria-hidden="true" className={`pointer-events-none absolute top-1/2 -translate-x-1/2 -translate-y-1/2 ${className}`} style={{ left: carCentre(pct) }}
         width={CAR_W} height="16" viewBox="0 0 34 16">
      <rect width="34" height="16" rx="3" fill="#E8EBE5" /><path d="M9 3V13M24 3V13" stroke="#0B0C0B" strokeWidth="3" />
    </svg>
  )
}
