import { describe, expect, it } from 'vitest'
import { MIN_TOP_HEIGHT, topFraming } from './framing'

const visibleHalf = (height: number, fovDeg: number, aspect: number) => {
  const v = height * Math.tan((fovDeg * Math.PI) / 360)
  return { halfY: v, halfX: v * aspect }
}

describe('topFraming (top-down auto-framing)', () => {
  const boxes = [{ x: 0, y: -20, r: 2.5 }, { x: 0, y: 30, r: 2.5 }] // two cars 50 m apart north-south
  it('centres on both vehicles and fits them, with margin, on a wide screen', () => {
    const f = topFraming(boxes, 50, 16 / 9)
    expect(f.cy).toBeCloseTo(5, 6)
    const { halfY } = visibleHalf(f.height, 50, 16 / 9)
    expect(halfY).toBeGreaterThan(25 + 2.5) // the north-south spread fits the screen height
  })
  it('zooms out further on a portrait phone, where the width limits the view', () => {
    const side = [{ x: -20, y: 0, r: 2.5 }, { x: 20, y: 0, r: 2.5 }] // 40 m apart east-west
    const wide = topFraming(side, 50, 16 / 9), phone = topFraming(side, 50, 390 / 400)
    expect(phone.height).toBeGreaterThan(wide.height)
    expect(visibleHalf(phone.height, 50, 390 / 400).halfX).toBeGreaterThan(20 + 2.5)
  })
  it('never comes closer than the minimum height (two cars touching still show the junction)', () => {
    expect(topFraming([{ x: 0, y: 0, r: 2.5 }, { x: 1, y: 1, r: 2.5 }], 50, 1.5).height).toBe(MIN_TOP_HEIGHT)
  })
})
