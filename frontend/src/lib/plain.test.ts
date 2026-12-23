import { describe, expect, it } from 'vitest'
import type { Fact } from '../types'
import { confidenceReason, diagnosticReason, factSentence, inferredNote, plainError, plainText, reconLines } from './plain'

const fact = (type: string, value: Record<string, unknown>, actor: 'A' | 'B' = 'A'): Fact => ({
  id: 'F1', actor, type, t: 2, value, confidence: 0.9, source: 'video', evidence: {}, status: 'measured', alternative: null,
})

describe('factSentence', () => {
  it('says what was measured in a sentence with the key numbers', () => {
    expect(factSentence(fact('speed_over_limit', { speed_mph: 41, limit_mph: 35, over_mph: 6 })))
      .toBe('Driver A was going 41 mph where the limit is 35 mph (6 mph over).')
    expect(factSentence(fact('oncoming_ttc_s', { ttc_s: 2.6, other: 'A', distance_m: 30 }, 'B')))
      .toBe('When driver B turned, driver A was 2.6 s (98 ft) away.')
    expect(factSentence(fact('signal_state_at_entry', { signal_state: 'green' }, 'B')))
      .toBe("Driver B's light was green when driver B entered the intersection.")
    expect(factSentence(fact('impact', { impact_type: 'angle', contact: { A: 'front', B: 'right_side' }, closing_speed_ms: 13.1 })))
      .toBe("The crash was a side (angle) impact: driver A's front hit driver B's right side, closing at 29 mph.")
    expect(factSentence(fact('could_avoid', { could_avoid: false, stop_distance_m: 51.5, gap_m: 47.6, speed_mph: 41 })))
      .toBe("Driver A couldn't have stopped in time: stopping from 41 mph takes about 169 ft, and the gap was 156 ft.")
  })
  it('leaves out a number the fact does not carry instead of printing undefined', () => {
    const s = factSentence(fact('could_avoid', { could_avoid: false, stop_distance_m: 51.5, gap_m: 47.6 }))
    expect(s).toBe("Driver A couldn't have stopped in time: stopping takes about 169 ft, and the gap was 156 ft.")
  })
  it('never shows a field name, even for a fact type it does not know', () => {
    const s = factSentence(fact('new_kind_of_fact', { some_field: 'a_value', other_number: 3 }))
    expect(s).not.toMatch(/[a-z]+_[a-z]+/)
    expect(s).toContain('3')
  })
})

describe('diagnosticReason', () => {
  it('turns a missing measurement into a plain reason', () => {
    expect(diagnosticReason(
      'missing: speed_over_limit for A was not extracted; it is produced only when a posted limit is known (entered by the user or read from the dashcam overlay)',
    )).toBe("Speed over the limit wasn't measured for driver A: it is worked out only when a posted limit is known.")
  })
  it('turns a failed condition into a plain reason', () => {
    expect(diagnosticReason('false: signal_state_at_entry.signal_state = green for A (needs eq red), confidence 0.53'))
      .toBe("Driver A's light on entry was green; this rule needs red.")
    expect(diagnosticReason('false: could_avoid.could_avoid = False for B (needs eq True), confidence 0.39'))
      .toBe('Whether driver B could have stopped in time: no; this rule needs yes.')
  })
  it('says a condition that held, plainly', () => {
    expect(diagnosticReason('held: turning_left. = present (exists True), confidence 0.92')).toBe('A left turn was measured.')
    expect(diagnosticReason('held: oncoming_ttc_s.ttc_s = 2.6 (lt 4.0), confidence 0.85'))
      .toBe('How far away the oncoming vehicle was: 2.6 (needed less than 4).')
  })
  it('falls back to plain words for anything else', () => {
    expect(diagnosticReason('some_new reason_text')).not.toMatch(/[a-z]+_[a-z]+/)
  })
})

describe('confidenceReason', () => {
  it('explains a margin-of-error reason without field names', () => {
    const s = confidenceReason('oncoming_ttc_s for B: ttc_s = 2.60 with sigma 0.40; at -1 sigma no primary rule holds')
    expect(s).not.toMatch(/[a-z]+_[a-z]+|sigma/)
    expect(s).toContain('driver B')
  })
  it("says when the only violation rests on a light worked out from the other driver's light", () => {
    const s = confidenceReason(
      "the only violation charged to B rests on a light state inferred from A's light, not read from the video; a light worked out from another approach can be wrong (for example during an all-red interval or a protected left-arrow phase)",
    )
    expect(s).toBe(
      "CrashLens reads only driver A's light and works out driver B's from it, which can be wrong (for example during an all-red interval or a protected left-arrow phase).",
    )
  })
})

describe('reconLines', () => {
  it('describes the reconstruction in plain words', () => {
    const lines = reconLines({
      camera_height_m: 1.32, focal_source: 'homography', ego_frames_ok: 60, ego_frames_total: 69, other_cls: 'car',
      other_frames: 48, signal_source: 'none', signals_inferred: [],
    } as never)
    expect(lines).toEqual([
      ['Camera setup', '1.32 m above the road · lens angle measured from the road'],
      ["How well your car's motion was measured", '87% of the clip'],
      ['Other vehicle', 'car, tracked for 4.8 s'],
      ['Traffic light', 'Signal not visible'],
    ])
  })
})

describe('plainError and plainText', () => {
  it('drops status codes and request paths', () => {
    expect(plainError(new Error("400 This file couldn't be opened as a video. (POST /cases)")))
      .toBe("This file couldn't be opened as a video.")
    expect(plainError(new Error('Failed to fetch'))).toBe("CrashLens isn't running. Start it with make dev, then reload.")
  })
  it('replaces field names with words', () => {
    expect(plainText('speed_over_limit based on a photo')).toBe('speed over the limit based on a photo')
  })
  it('a speed difference inside twice its own error is too close to call, in whole numbers (red-light sample F1)', () => {
    const f = { id: 'F1', type: 'speed_over_limit', actor: 'A', t: 0, value: { speed_mph: 36.6, limit_mph: 35, over_mph: 1.6, over_mph_sigma: 31.73 }, evidence: {} }
    expect(factSentence(f as never)).toBe("Driver A was going 37 mph where the limit is 35 mph. Too close to call: the difference is smaller than the speed measurement's own error.")
  })
  it('an inferred light says so, wherever the fact is shown (red-light sample F4)', () => {
    const f = { id: 'F4', type: 'signal_state_at_entry', actor: 'B', t: 0, value: { signal_state: 'red', crossed_stop_line: true },
      evidence: { inferred: true, method: "inferred from A's light: same phase on the same axis, opposite across" } }
    expect(factSentence(f as never)).toBe('Driver B’s light was probably red when driver B entered the intersection (worked out from driver A’s light).'.replace(/’/g, "'"))
    expect(inferredNote(f as never)).toBe("Worked out from driver A's light, not read from the video.")
  })
})
