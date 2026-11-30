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
