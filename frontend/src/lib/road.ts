import type { Road as RoadSpec, Vehicle } from '../types'

const MIN_EXTENT = 150 // metres each way from the centre
const MARGIN = 30 // metres of road beyond the farthest vehicle position
const SIDE_MARGIN = 2 // metres of shoulder beyond a vehicle outside the lanes
const HALF_CAR = 0.9 // half a car's width


/** How far the road must reach (T-05): every vehicle position, assumed ones included, lies on it with margin.
 * Length extends the lanes; a vehicle outside the lanes gets an unmarked shoulder out to it, so the lane lines
 * stay where they were measured and a vehicle that really was off the lanes still reads as off them. */
export function roadExtent(road: RoadSpec, vehicles: Vehicle[] = []): { extent: number; shoulder: number } {
  const half = road.lanes_per_dir * road.lane_width_m
  let extent = MIN_EXTENT
  let shoulder = 0
  for (const v of vehicles)
    for (const p of v.track) {
      extent = Math.max(extent, Math.abs(p.y) + MARGIN)
      const out = Math.abs(p.x) + HALF_CAR - half // how far the car's body reaches past the lanes
      if (out > 0) shoulder = Math.max(shoulder, out + SIDE_MARGIN)
    }
  return { extent: Math.ceil(extent), shoulder: Math.max(0, Math.ceil(shoulder * 10 - 1e-6) / 10) }
}

/** A flat rectangle on the ground, in scene metres: centre (cx, cy), size sx (east) by sy (north). */
export interface Rect { cx: number; cy: number; sx: number; sy: number }

const WALK = 2.4 // sidewalk width (m)

/** Where the sidewalks go: beside the north-south carriageway (and its shoulder) and, at an intersection, beside the
 * east-west one too, each split where the other road crosses, so no sidewalk is ever drawn across asphalt. */
export function sidewalkSlabs(road: RoadSpec, extent: number, shoulder: number): Rect[] {
  const half = road.lanes_per_dir * road.lane_width_m
  const crossing = road.template.startsWith('intersection') || road.template === 't_junction'
  const out: Rect[] = []
  const nsX = half + shoulder + WALK / 2
  if (!crossing) {
    for (const side of [1, -1]) out.push({ cx: side * nsX, cy: 0, sx: WALK, sy: 2 * extent })
    return out
  }
  // four corners: each has a north-south walk and an east-west walk, both running from the corner outwards
  const inner = half + shoulder // where the crossing road's edge is, on the far axis
  const len = extent - inner
  for (const sx of [1, -1])
    for (const sy of [1, -1]) {
      out.push({ cx: sx * nsX, cy: sy * (inner + len / 2), sx: WALK, sy: len }) // along the north-south road
      out.push({ cx: sx * (inner + WALK + (len - WALK) / 2), cy: sy * (half + WALK / 2), sx: len - WALK, sy: WALK }) // along the east-west road
    }
  return out
}
