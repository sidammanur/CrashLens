import { describe, expect, it } from 'vitest'
import { STEPS, stepOf } from './steps'

describe('the five steps', () => {
  it('are Clip, Moment, Lane, Other car, Result', () => expect([...STEPS]).toEqual(['Clip', 'Moment', 'Lane', 'Other car', 'Result']))
  it('maps each pipeline stage to the step on screen', () => {
    expect(stepOf('uploaded')).toBe(0)
    expect(stepOf('awaiting_impact')).toBe(1)
    expect(stepOf('awaiting_calibration')).toBe(2)
    expect(stepOf('awaiting_calibration', { calStep: 'other' })).toBe(3)
    expect(stepOf('reconstructing')).toBe(4)
    expect(stepOf('done')).toBe(4)
  })
  it('re-picking the moment or the lane shows that step', () => {
    expect(stepOf('done', { adjusting: true })).toBe(1)
    expect(stepOf('done', { calibrating: true })).toBe(2)
  })
})
