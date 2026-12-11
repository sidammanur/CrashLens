import { describe, expect, it } from 'vitest'
import { evidenceWindow, plainWindow } from './format'

describe('evidenceWindow', () => {
  it('names the window and the sample types a fact used', () => {
    expect(evidenceWindow({ window_s: [2.6, 4.9], samples: { measured: 9, interpolated: 16, assumed: 0 } }))
      .toBe('used 2.6–4.9 s · 9 measured, 16 interpolated')
  })
  it('is null for facts that are not from a track', () => {
    expect(evidenceWindow({ method: "dashcam's burned-in speed overlay" })).toBeNull()
  })
})

describe('plainWindow', () => {
  it('says the window and the sample counts in words, singular when there is one', () => {
    expect(plainWindow({ window_s: [4.9, 5.3], samples: { interpolated: 1 } })).toBe('From 4.9–5.3 s of the video (1 filled in over a short gap)')
    expect(plainWindow({ window_s: [4.2, 4.8], samples: { measured: 6, interpolated: 12 } }))
      .toBe('From 4.2–4.8 s of the video (6 moments measured, 12 filled in over short gaps)')
  })
})

