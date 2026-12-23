import { describe, expect, it } from 'vitest'
import { inferredRedNote, inferredSignals, sampleOutcome } from './sampleOutcome'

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

describe('inferredRedNote', () => {
  const scene = { signals: [{ id: 'SA', faces: 'A', states: [{ t: 0, s: 'green' }] }, { id: 'SB', faces: 'B', states: [{ t: 0, s: 'red' }] }] }
  it('explains the red heads in view when B’s red light was worked out', () => {
    expect(inferredRedNote(scene as never, ['SB'])).toBe("The red lights in view face driver B. CrashLens reads only driver A's light and works out B's from it.")
  })
  it('says nothing when no inferred light is red, or none is inferred', () => {
    expect(inferredRedNote(scene as never, [])).toBeNull()
    expect(inferredRedNote({ signals: [{ id: 'SB', faces: 'B', states: [{ t: 0, s: 'green' }] }] } as never, ['SB'])).toBeNull()
  })
})

describe('which samples go on the site', () => {
  it('rendered samples only when B is within 1 m; the details say how the corners were placed', async () => {
    const { onSite, cornersNote } = await import('./sampleOutcome')
    expect(onSite({ slug: 'left-turn', kind: 'synthetic', error: { b_rel_m: 0.736, t: 4.7 } })).toBe(true)
    expect(onSite({ slug: 'lane-change', kind: 'synthetic', error: { b_rel_m: 5.185, t: 4.7 } })).toBe(false)
    expect(onSite({ slug: 'x', kind: 'synthetic', error: null })).toBe(false)
    // the public limit is 1.5 m: red-light (1.26 m) and rear-end (1.40 m) are on, lane-change (5.19 m) stays off
    expect(onSite({ slug: 'red-light', kind: 'synthetic', error: { b_rel_m: 1.264, t: 4.7 } })).toBe(true)
    expect(onSite({ slug: 'rear-end', kind: 'synthetic', error: { b_rel_m: 1.403, t: 4.7 } })).toBe(true)
    expect(onSite({ slug: 'x', kind: 'synthetic', error: { b_rel_m: 1.51, t: 4.7 } })).toBe(false)
    expect(cornersNote({ slug: 'left-turn', kind: 'synthetic', run: { click_noise_px: 0, seed: 1 } })).toBe('Lane corners placed exactly')
  })
})

describe('which way the red lights in view face', () => {
  it('left turn: both on one road with green, so the reds face the cross street', async () => {
    const { redLightsNote } = await import('./sampleOutcome')
    const scene = (await import('../../public/samples/left-turn/scene.json')).default as never
    expect(redLightsNote(scene)).toBe('The red lights in view face the cross street, not either driver. Both drivers had green.')
  })
  it('red light: B from the cross street on red, so the reds face B', async () => {
    const { redLightsNote } = await import('./sampleOutcome')
    const scene = (await import('../../public/samples/red-light/scene.json')).default as never
    expect(redLightsNote(scene)).toBe("The red lights in view face driver B. CrashLens reads only A's light and works out B's from it.")
  })
  it('no lights: nothing to say', async () => {
    const { redLightsNote } = await import('./sampleOutcome')
    const scene = (await import('../../public/samples/rear-end/scene.json')).default as never
    expect(redLightsNote(scene)).toBeNull()
  })
})

describe("each sample's error, in feet", () => {
  it('says how far B is from where it really was, and when', async () => {
    const { errorNote } = await import('./sampleOutcome')
    expect(errorNote({ slug: 'left-turn', kind: 'synthetic', error: { b_rel_m: 0.736, t: 4.7 }, impact_t: 5.04 }))
      .toBe('Car B is 2.4 ft from where it really was, 0.3 s before the impact')
    expect(errorNote({ slug: 'rear-end', kind: 'synthetic', error: { b_rel_m: 1.403, t: 4.7 }, impact_t: 5.06 }))
      .toBe('Car B is 4.6 ft from where it really was, 0.4 s before the impact')
    expect(errorNote({ slug: 'x', kind: 'synthetic', error: null })).toBeNull()
  })
})
