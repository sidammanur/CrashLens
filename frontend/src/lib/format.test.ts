import { describe, expect, it } from 'vitest'
import { evidenceWindow } from './format'

describe('evidenceWindow', () => {
  it('names the window and the sample types a fact used', () => {
    expect(evidenceWindow({ window_s: [2.6, 4.9], samples: { measured: 9, interpolated: 16, assumed: 0 } }))
      .toBe('used 2.6–4.9 s · 9 measured, 16 interpolated')
  })
  it('is null for facts that are not from a track', () => {
    expect(evidenceWindow({ method: "dashcam's burned-in speed overlay" })).toBeNull()
  })
})
