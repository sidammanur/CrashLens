import { describe, expect, it } from 'vitest'
import { STEPS, stepOf } from './steps'

describe('stepOf', () => {
  it('six steps in the real order; the upload form covers the first two', () => {
    expect(STEPS).toEqual(['Video', 'About the crash', 'Impact', 'Calibrate', 'Other vehicle', 'Results & evidence'])
  })

  it('maps each pipeline stage to the step (or steps) it leads to', () => {
    expect(stepOf('analyzing')).toEqual([2, 2])
    expect(stepOf('awaiting_impact')).toEqual([2, 2])
    expect(stepOf('awaiting_calibration')).toEqual([3, 4]) // lane and other vehicle: one screen
    expect(stepOf('reconstructing')).toEqual([5, 5])
    expect(stepOf('done')).toEqual([5, 5])
    expect(stepOf(undefined)).toEqual([2, 2])
  })

  it('re-picking the impact or re-calibrating shows that step', () => {
    expect(stepOf('done', { adjusting: true })).toEqual([2, 2])
    expect(stepOf('done', { calibrating: true })).toEqual([3, 4])
  })
})
