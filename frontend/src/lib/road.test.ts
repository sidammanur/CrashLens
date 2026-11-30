import { describe, expect, it } from 'vitest'
import type { Road, Vehicle } from '../types'
import { roadExtent } from '../lib/road'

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
