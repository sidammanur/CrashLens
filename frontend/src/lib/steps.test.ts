import { describe, expect, it } from 'vitest'
import { STEPS, stepOf } from './steps'

describe('stepOf', () => {
  it('maps each pipeline stage to the step it leads to', () => {
    expect(STEPS).toEqual(['Upload', 'Impact', 'Mark the lane', 'Results'])
    expect(stepOf('analyzing')).toBe(0)
    expect(stepOf('awaiting_impact')).toBe(1)
    expect(stepOf('awaiting_calibration')).toBe(2)
    expect(stepOf('reconstructing')).toBe(3)
    expect(stepOf(undefined)).toBe(0)
  })

  it('re-picking the impact or re-calibrating shows that step', () => {
    expect(stepOf('done', { adjusting: true })).toBe(1)
    expect(stepOf('done', { calibrating: true })).toBe(2)
  })
})
