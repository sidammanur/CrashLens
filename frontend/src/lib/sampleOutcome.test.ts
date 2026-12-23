import { describe, expect, it } from 'vitest'
import { inferredSignals, sampleOutcome } from './sampleOutcome'

describe('sampleOutcome: one line, never more certain than the verdict', () => {
  it('a low-confidence verdict', () => {
    expect(sampleOutcome('Cross traffic runs a red light', { split: { A: 0, B: 1 }, split_range: { A: [0, 0.5], B: [0.5, 1] }, confidence_level: 'low' }))
      .toBe('Cross traffic runs a red light. Driver B is probably mostly at fault. Low confidence. (B 50–100 %)')
  })
  it('an abstention gives the reason', () => {
    expect(sampleOutcome('Unsafe lane change', { split: null, split_range: null, confidence_level: null } as never, "Abstains: B already looked inside A's lane."))
      .toBe("Unsafe lane change. No verdict: B already looked inside A's lane.")
  })
})

describe('inferredSignals', () => {
  it('marks the light facing the driver whose light was worked out', () => {
    const scene = { signals: [{ id: 'SA', faces: 'A' }, { id: 'SB', faces: 'B' }] }
    const facts = [{ type: 'signal_state_at_entry', actor: 'B', evidence: { inferred: true } }, { type: 'signal_state_at_entry', actor: 'A', evidence: {} }]
    expect(inferredSignals(scene as never, facts as never)).toEqual(['SB'])
  })
})
