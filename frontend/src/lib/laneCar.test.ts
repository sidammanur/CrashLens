import { describe, expect, it } from 'vitest'
import { carCentre } from './laneCar'

describe('the lane car stays on its line', () => {
  it('at the ends its centre is half a car in from each edge', () => {
    expect(carCentre(0)).toBe('calc(17px + (100% - 34px) * 0)')
    expect(carCentre(100)).toBe('calc(17px + (100% - 34px) * 1)')
  })
  it('clamps out-of-range positions', () => expect(carCentre(140)).toBe(carCentre(100)))
})
