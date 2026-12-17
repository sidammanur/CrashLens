import { describe, expect, it } from 'vitest'
import type { Road, Vehicle } from '../types'
import { roadExtent, sidewalkSlabs, type Rect } from '../lib/road'

const road: Road = { template: 'straight_multilane', lanes_per_dir: 1, lane_width_m: 3.6, stop_line_offset_m: 7.5 } as Road
const veh = (pts: [number, number][]): Vehicle => ({ track: pts.map(([x, y], i) => ({ t: i, x, y, heading: 0, speed: 0, sigma: 0 })) }) as unknown as Vehicle

describe('roadExtent', () => {
  it('reaches every vehicle position with margin (the bridge case starts B 174 m out)', () => {
    const { extent } = roadExtent(road, [veh([[0, 0]]), veh([[-1.8, 174.5]])])
    expect(extent).toBeGreaterThanOrEqual(174.5 + 30)
  })
  it('adds a shoulder only for a vehicle outside the lanes', () => {
    expect(roadExtent(road, [veh([[1.8, 10]])]).shoulder).toBe(0)
    expect(roadExtent(road, [veh([[-6.0, 10]])]).shoulder).toBeCloseTo(5.3, 1)
  })
  it('keeps the default length for short scenes', () => {
    expect(roadExtent(road, [veh([[0, 20]])]).extent).toBe(150)
  })
})

describe('sidewalkSlabs (continuous road, no pale strips across a carriageway)', () => {
  const overlaps = (a: Rect, b: Rect) =>
    Math.abs(a.cx - b.cx) * 2 < a.sx + b.sx - 1e-6 && Math.abs(a.cy - b.cy) * 2 < a.sy + b.sy - 1e-6
  const carriageways = (half: number, extent: number, shoulder: number, crossing: boolean): Rect[] => [
    { cx: 0, cy: 0, sx: 2 * (half + shoulder), sy: 2 * extent },
    ...(crossing ? [{ cx: 0, cy: 0, sx: 2 * extent, sy: 2 * half }] : []),
  ]
  it('at an intersection, splits every sidewalk at the crossing road, so none lies on asphalt', () => {
    const road = { template: 'intersection_signal_4way', lanes_per_dir: 1, lane_width_m: 3.66, stop_line_offset_m: 7.5 } as Road
    const slabs = sidewalkSlabs(road, 150, 0)
    expect(slabs).toHaveLength(8) // four corners, two walks each
    for (const s of slabs) for (const c of carriageways(3.66, 150, 0, true)) expect(overlaps(s, c)).toBe(false)
  })
  it('on a straight road, runs both sidewalks the whole length beside the shoulder', () => {
    const road = { template: 'straight_multilane', lanes_per_dir: 2, lane_width_m: 3.5, stop_line_offset_m: 0 } as Road
    const slabs = sidewalkSlabs(road, 200, 1.5)
    expect(slabs).toHaveLength(2)
    expect(slabs.every((s) => s.sy === 400)).toBe(true)
    for (const s of slabs) for (const c of carriageways(7, 200, 1.5, false)) expect(overlaps(s, c)).toBe(false)
  })
})
