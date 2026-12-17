import { mph } from './format'
import { preImpactReading } from './track'
import type { Vehicle } from '../types'

/** One plain line per vehicle for "Speeds just before impact": the last speed seen in the video (or carried across a
 * brief gap in it) at least 0.3 s before contact; never an assumed speed. */
export function speedSummary(vehicles: readonly Vehicle[], impactT: number): string[] {
  return vehicles.map((v) => {
    const r = preImpactReading(v.track, impactT)
    if (!r) return `${v.id}: not measured in the last second (${v.id === 'A' ? "the camera car's own motion was lost" : 'out of view'})`
    const how = r.kind === 'interpolated' ? ', across a brief gap in the video' : r.kind === 'measured' ? ', seen in the video' : ''
    return `${v.id}: ${mph(r.speed)} mph at ${r.t.toFixed(1)} s${how}`
  })
}
