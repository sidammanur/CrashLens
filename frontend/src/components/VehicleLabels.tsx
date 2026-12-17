import { useFrame, useThree } from '@react-three/fiber'
import { type RefObject } from 'react'
import { Vector3 } from 'three'
import { poseAt, toThree } from '../lib/track'
import { vehicleLabel } from '../lib/vehicleLook'
import { useReplay, useReplayApi } from '../store'
import type { Vehicle } from '../types'
import { DRIVER_COLOR } from './Car'

export type LabelEls = Record<string, HTMLDivElement | null>
const v = new Vector3()

/** Inside the Canvas: each frame, put every A/B label over its vehicle (hidden when behind the camera, or in that
 * driver's own view). Plain DOM labels, moved by ref: no second React root (drei's Html raced React 19's StrictMode
 * double mount and lost a label). */
export function LabelProjector({ vehicles, heights, els }: {
  vehicles: Vehicle[]; heights: Record<string, number>; els: RefObject<LabelEls>
}) {
  const replay = useReplayApi()
  const { camera, size } = useThree()
  useFrame(() => {
    const { t, camera: mode } = replay.getState()
    for (const veh of vehicles) {
      const el = els.current?.[veh.id]
      if (!el) continue
      const p = poseAt(veh.track, t)
      const [x, , z] = toThree(p.x, p.y)
      v.set(x, (heights[veh.id] ?? 1.5) + 1.4, z).project(camera)
      const hidden = v.z > 1 || mode === (veh.id === 'A' ? 'driverA' : 'driverB')
      el.style.display = hidden ? 'none' : 'block'
      el.style.transform =
        `translate(-50%, -50%) translate(${((v.x + 1) / 2) * size.width}px, ${((1 - v.y) / 2) * size.height}px)`
    }
  })
  return null
}

/** Outside the Canvas: the A/B labels themselves (driver colour, current speed or why it's not shown). */
export function VehicleLabelOverlay({ vehicles, impactT, els }: {
  vehicles: Vehicle[]; impactT?: number; els: RefObject<LabelEls>
}) {
  const t = useReplay((s) => s.t)
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden">
      {vehicles.map((veh) => {
        const label = vehicleLabel(veh, t, impactT)
        return (
          <div key={veh.id} ref={(el) => { if (els.current) els.current[veh.id] = el }}
               className="absolute left-0 top-0" style={{ display: 'none' }}>
            {/* a measurement chip: the vehicle's letter, then its reading in a white box */}
            <div className="flex items-center gap-2 whitespace-nowrap rounded-sm py-1 pl-2 pr-1 font-mono text-xs text-white"
                 style={{ background: DRIVER_COLOR[veh.id] }}>
              <span title={label.title} className="sr-only">{label.text}</span>
              <span aria-hidden="true" className="font-medium">{veh.id}</span>
              <span aria-hidden="true" className="rounded-sm bg-white px-2 py-0.5 text-slate-100">
                {label.text.replace(/^[AB]\s*·\s*/, '')}
              </span>
            </div>
          </div>
        )
      })}
    </div>
  )
}
