import { describe, expect, it } from 'vitest'
import { shiftAlong } from './shiftAlong'

const scene = { vehicles: [
  { id: 'A', track: [{ t: 0, x: 0, y: 0, heading: Math.PI / 2, speed: 10 }, { t: 1, x: 0, y: 10, heading: Math.PI / 2, speed: 10 }] },
  { id: 'B', track: [{ t: 0, x: 5, y: 5, heading: 0, speed: 3 }] },
] } as never

describe('shiftAlong: car A moved back (farther) or forward along its own heading', () => {
  it('moves only that car, by the distance, against its heading for a positive shift', () => {
    const s = shiftAlong(scene, 'A', 12) as { vehicles: { id: string; track: { x: number; y: number }[] }[] }
    expect(s.vehicles[0].track[0].y).toBeCloseTo(-12)
    expect(s.vehicles[0].track[1].y).toBeCloseTo(-2)
    expect(s.vehicles[1].track[0]).toMatchObject({ x: 5, y: 5 })
  })
})
