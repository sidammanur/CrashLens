/** The gap between the two vehicles' footprints at the impact time. A crash is the moment the footprints touch; if they
 * are still metres apart then, the measured positions disagree, and the replay says so instead of hiding it. */
import { poseAt } from './track'
import type { Vehicle } from '../types'

export const GAP_MARKER_M = 2 // show the marker when the footprints are more than this far apart

type P = [number, number]
export interface Footprint { x: number; y: number; heading: number; length: number; width: number }
export interface Gap { distance: number; from: P; to: P }

function corners(f: Footprint): P[] {
  const dx = Math.cos(f.heading), dy = Math.sin(f.heading)
  const nx = -dy, ny = dx
  const l = f.length / 2, w = f.width / 2
  return [[l, w], [l, -w], [-l, -w], [-l, w]].map(([a, b]) => [f.x + a * dx + b * nx, f.y + a * dy + b * ny] as P)
}

function overlaps(a: P[], b: P[]): boolean {
  for (const poly of [a, b])
    for (let i = 0; i < 4; i++) {
      const [x1, y1] = poly[i], [x2, y2] = poly[(i + 1) % 4]
      const ax = -(y2 - y1), ay = x2 - x1
      const proj = (q: P[]) => q.map(([x, y]) => x * ax + y * ay)
      const pa = proj(a), pb = proj(b)
      if (Math.max(...pa) < Math.min(...pb) || Math.max(...pb) < Math.min(...pa)) return false
    }
  return true
}

function closestOnSegment(p: P, s0: P, s1: P): P {
  const vx = s1[0] - s0[0], vy = s1[1] - s0[1]
  const k = Math.max(0, Math.min(1, ((p[0] - s0[0]) * vx + (p[1] - s0[1]) * vy) / (vx * vx + vy * vy || 1)))
  return [s0[0] + k * vx, s0[1] + k * vy]
}

/** Shortest distance between two oriented rectangles (0 when they touch or overlap), with the closest points. */
export function footprintGap(a: Footprint, b: Footprint): Gap {
  const ca = corners(a), cb = corners(b)
  if (overlaps(ca, cb)) return { distance: 0, from: [a.x, a.y], to: [b.x, b.y] }
  let best: Gap = { distance: Infinity, from: [0, 0], to: [0, 0] }
  const tryPairs = (pts: P[], poly: P[], swap: boolean) => {
    for (const p of pts)
      for (let i = 0; i < 4; i++) {
        const q = closestOnSegment(p, poly[i], poly[(i + 1) % 4])
        const d = Math.hypot(p[0] - q[0], p[1] - q[1])
        if (d < best.distance) best = swap ? { distance: d, from: q, to: p } : { distance: d, from: p, to: q }
      }
  }
  tryPairs(ca, cb, false)
  tryPairs(cb, ca, true)
  return best
}

/** The gap at the impact time when it is over GAP_MARKER_M, else null (no marker). */
export function impactGap(vehicles: readonly Vehicle[], impactT: number): Gap | null {
  const a = vehicles.find((v) => v.id === 'A'), b = vehicles.find((v) => v.id === 'B')
  if (!a || !b || a.track.length === 0 || b.track.length === 0) return null
  const fp = (v: Vehicle): Footprint => {
    const p = poseAt(v.track, impactT)
    return { x: p.x, y: p.y, heading: p.heading, length: v.size[0], width: v.size[1] }
  }
  const g = footprintGap(fp(a), fp(b))
  return g.distance > GAP_MARKER_M ? g : null
}
