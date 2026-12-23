import { describe, expect, it } from 'vitest'
import { openingFrame } from './viewer'

const track = (kinds: [number, string][]) => kinds.map(([t, kind]) => ({ t, x: 0, y: 0, heading: 0, speed: 10, kind }))
const scene = (b: [number, string][]) => ({ impact: { t: 5 }, vehicles: [
  { id: 'A', track: track([[3, 'measured'], [3.5, 'measured'], [4, 'measured'], [4.5, 'measured'], [5, 'measured']]) },
  { id: 'B', track: track(b) },
] }) as never

describe('openingFrame: the results viewer opens just before impact with both cars seen', () => {
  it('half a second before impact when both are seen there', () => {
    expect(openingFrame(scene([[4.5, 'measured'], [5, 'measured']]))).toBeCloseTo(4.5)
  })
  it('earlier, if B is only assumed just before impact', () => {
    expect(openingFrame(scene([[3.5, 'measured'], [4, 'assumed'], [4.5, 'assumed']]))).toBeCloseTo(3.5)
  })
})
