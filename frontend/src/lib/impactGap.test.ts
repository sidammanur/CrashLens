import { describe, expect, it } from 'vitest'
import type { Vehicle } from '../types'
import { GAP_MARKER_M, footprintGap, impactGap } from './impactGap'

const box = (x: number, y: number, heading: number, l = 4.5, w = 1.8) => ({ x, y, heading, length: l, width: w })
const veh = (id: 'A' | 'B', x: number, y: number, heading: number): Vehicle =>
  ({ id, type: 'compact_sedan', size: [4.5, 1.8], color: '', track: [{ t: 5, x, y, heading, speed: 10, sigma: 0.3, kind: 'measured' }] }) as unknown as Vehicle

describe('footprintGap', () => {
  it('is 0 when the footprints touch or overlap', () => {
    expect(footprintGap(box(0, 0, Math.PI / 2), box(0, 4, Math.PI / 2)).distance).toBe(0)
  })
  it('measures the shortest distance between two separated footprints, with the closest points', () => {
    const g = footprintGap(box(0, 0, Math.PI / 2), box(0, 10, Math.PI / 2)) // nose at y=2.25, tail at y=7.75
    expect(g.distance).toBeCloseTo(5.5, 6)
    expect(g.from[1]).toBeCloseTo(2.25, 6)
    expect(g.to[1]).toBeCloseTo(7.75, 6)
  })
  it('handles rotated footprints (side gap of a T-bone)', () => {
    const g = footprintGap(box(0, 0, 0), box(0, 4, Math.PI / 2)) // A across, half-width 0.9; B along, tail at 4-2.25
    expect(g.distance).toBeCloseTo(4 - 2.25 - 0.9, 6)
  })
})

describe('impactGap (the replay marker)', () => {
  it('is shown only when the footprints are more than 2 m apart at the impact time', () => {
    expect(GAP_MARKER_M).toBe(2)
    expect(impactGap([veh('A', 0, 0, Math.PI / 2), veh('B', 0, 5, Math.PI / 2)], 5)).toBeNull() // 0.5 m
    const g = impactGap([veh('A', 0, 0, Math.PI / 2), veh('B', 0, 10, Math.PI / 2)], 5)
    expect(g?.distance).toBeCloseTo(5.5, 6)
  })
})
