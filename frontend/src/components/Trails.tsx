import { Line } from '@react-three/drei'
import { useMemo } from 'react'
import { kindRuns, lowerIndex, poseAt, toThree } from '../lib/track'
import { useReplay } from '../store'
import type { TrackSample, Vehicle } from '../types'
import { DRIVER_COLOR } from './Car'

/** Trail styles by sample type (T-01): solid = measured, dashed with a widening band = interpolated across a short
 * gap, faint dashed = assumed (not visible: outside the measured span, a long gap, the post-impact model), fainter
 * dashed = unreliable (physically implausible for the vehicle type; never used in a finding). */
export const TRAIL_STYLE = {
  measured: { dashed: false, opacity: 0.85, label: 'measured (seen in the video)' },
  interpolated: { dashed: true, opacity: 0.7, label: 'filled in (short gap, ≤ 0.3 s)' },
  assumed: { dashed: true, opacity: 0.25, label: 'assumed (not visible)' },
  unreliable: { dashed: true, opacity: 0.15, label: 'unreliable (physically implausible, not used)' },
} as const

export function Trail({ vehicle }: { vehicle: Vehicle }) {
  const t = useReplay((s) => s.t)
  const idx = lowerIndex(vehicle.track, t)
  const runs = useMemo(() => {
    const now = poseAt(vehicle.track, t)
    const upto: TrackSample[] = [...vehicle.track.slice(0, idx + 1), { ...now, t, kind: vehicle.track[idx]?.kind }]
    return kindRuns(upto).filter((r) => r.samples.length >= 2)
  }, [vehicle.track, idx, t])
  const color = DRIVER_COLOR[vehicle.id]
  return (
    <>
      {runs.map((r, i) => {
        const st = TRAIL_STYLE[r.kind]
        const pts = r.samples.map((p) => toThree(p.x, p.y, 0.1))
        return (
          <group key={`${r.kind}-${i}`}>
            <Line points={pts} color={color} lineWidth={2} transparent opacity={st.opacity}
                  dashed={st.dashed} dashSize={1.2} gapSize={0.8} />
            {r.kind === 'interpolated' && [1, -1].map((side) => (
              <Line key={side} color={color} lineWidth={1} transparent opacity={0.35}
                    points={r.samples.map((p) => {
                      const w = side * Math.max(p.sigma, 0.2) // the band widens with the uncertainty in the gap
                      return toThree(p.x - Math.sin(p.heading) * w, p.y + Math.cos(p.heading) * w, 0.1)
                    })} />
            ))}
          </group>
        )
      })}
    </>
  )
}

export function TrailLegend() {
  return (
    <div aria-label="Trail legend" className="pointer-events-none absolute bottom-2 left-2 rounded bg-slate-950/80 px-2 py-1 text-[11px] text-slate-200">
      {(Object.keys(TRAIL_STYLE) as (keyof typeof TRAIL_STYLE)[]).map((k) => (
        <div key={k} className="flex items-center gap-2">
          <svg width="28" height="6" aria-hidden="true">
            <line x1="0" y1="3" x2="28" y2="3" stroke="currentColor" strokeWidth="2" opacity={Math.max(0.35, TRAIL_STYLE[k].opacity)}
                  strokeDasharray={TRAIL_STYLE[k].dashed ? '5 3' : undefined} />
          </svg>
          <span>{TRAIL_STYLE[k].label}</span>
        </div>
      ))}
    </div>
  )
}
