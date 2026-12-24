import { describe, expect, it } from 'vitest'
import type { Road, Vehicle } from '../types'
import { crossingMarks, roadExtent, sidewalkSlabs, stopBandCentre, type Rect } from '../lib/road'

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
  it('at an intersection, a car on the crossing road gets no shoulder (the red-light scene)', async () => {
    const scene = (await import('../../public/samples/red-light/scene.json')).default as unknown as { road: Road; vehicles: Vehicle[] }
    expect(roadExtent(scene.road, scene.vehicles).shoulder).toBe(0)
  })
  it('at an intersection, a car that really is off the road away from the crossing still gets one', () => {
    const cross: Road = { ...road, template: 'intersection_signal_4way' }
    expect(roadExtent(cross, [veh([[-6.0, 40]])]).shoulder).toBeCloseTo(5.3, 1)
    expect(roadExtent(cross, [veh([[-60.0, 1.0]])]).shoulder).toBe(0) // on the crossing road, 60 m out
    expect(roadExtent(cross, [veh([[-180.0, 1.0]])]).extent).toBeGreaterThanOrEqual(210) // which lengthens it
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

describe('crosswalks and stop lines', () => {
  const at = (lanes: number) => crossingMarks({ template: 'intersection_signal_4way', lanes_per_dir: lanes, lane_width_m: 3.66, stop_line_offset_m: 7.5 } as Road)
  it('one lane each way: where they always were', () => expect(at(1)).toEqual({ walk: expect.closeTo(5.36, 2), stop: 7.5 }))
  it('two lanes each way: both outside the intersection box (edge at 7.32 m), the stop line behind the crosswalk', () => {
    const { walk, stop } = at(2)
    expect(walk - 1.3).toBeGreaterThan(7.32) // the crosswalk's near edge is outside the box
    expect(stop).toBeGreaterThan(walk + 1.3) // and the stop line is behind it
  })
})

describe('the stop-line band (the light shown from above)', () => {
  it('two lanes each way: just before the stop line, outside the intersection box', () => {
    const road2 = { template: 'intersection_signal_4way', lanes_per_dir: 2, lane_width_m: 3.66, stop_line_offset_m: 7.5 } as Road
    const [x, y] = stopBandCentre(road2, Math.PI / 2) // a northbound approach: band south of the box
    expect(y).toBeLessThan(-crossingMarks(road2).stop)
    expect(Math.abs(y)).toBeGreaterThan(7.32)
    expect(x).toBeCloseTo(3.66, 1) // across the approach's two lanes
  })
})
