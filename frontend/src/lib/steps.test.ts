import { describe, expect, it } from 'vitest'
import { STEPS, stepOf } from './steps'

describe('stepOf', () => {
  it('seven steps in the real order; the upload form covers the first two; evidence before the results is optional', () => {
    expect(STEPS).toEqual(['Video', 'About the crash', 'Impact', 'Calibrate', 'Other vehicle', 'Evidence (optional)', 'Results & evidence'])
  })

  it('maps each pipeline stage to the step (or steps) it leads to', () => {
    expect(stepOf('analyzing')).toEqual([2, 2])
    expect(stepOf('awaiting_impact')).toEqual([2, 2])
    expect(stepOf('awaiting_calibration')).toEqual([3, 3]) // the lane first, one step lit at a time
    expect(stepOf('awaiting_calibration', { calStep: 'other' })).toEqual([4, 4]) // then the other vehicle
    expect(stepOf('reconstructing')).toEqual([6, 6])
    expect(stepOf('done')).toEqual([6, 6])
    expect(stepOf(undefined)).toEqual([2, 2])
  })

  it('the optional evidence step, while the analysis runs or once it is done', () => {
    expect(stepOf('reconstructing', { evidence: true })).toEqual([5, 5])
    expect(stepOf('done', { evidence: true })).toEqual([5, 5])
  })

  it('re-picking the impact or re-calibrating shows that step', () => {
    expect(stepOf('done', { adjusting: true })).toEqual([2, 2])
    expect(stepOf('done', { calibrating: true })).toEqual([3, 3])
  })
})
