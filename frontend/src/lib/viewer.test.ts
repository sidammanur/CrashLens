import { describe, expect, it } from 'vitest'
import { clampSplit, modesFor, nearImpact, readingAt, type Readings } from './viewer'

const R: Readings = { fps: 10, frames: [
  { t: 0.0, b: null, aMph: 30, bMph: null },
  { t: 0.1, b: [0.4, 0.5, 0.5, 0.6], aMph: 30.5, bMph: 12 },
  { t: 0.2, b: null, aMph: null, bMph: null },
] }

describe('viewer helpers', () => {
  it('reads the frame nearest to t, and nothing far from any frame', () => {
    expect(readingAt(R, 0.11)?.bMph).toBe(12)
    expect(readingAt(R, 0.19)?.aMph).toBeNull() // a frame without a measurement gives no number, never a guess
    expect(readingAt(R, 0.5)).toBeNull()
    expect(readingAt(null, 0.1)).toBeNull()
  })

  it('marks the impact for a short window around it', () => {
    expect(nearImpact(5.0, 5.04)).toBe(true)
    expect(nearImpact(4.7, 5.04)).toBe(false)
  })

  it('Truth only for synthetic samples (real footage has no ground truth)', () => {
    expect(modesFor('synthetic')).toEqual(['footage', 'reconstruction', 'compare', 'truth'])
    expect(modesFor('real')).toEqual(['footage', 'reconstruction', 'compare'])
  })

  it('keeps the split divider inside the frame', () => {
    expect(clampSplit(-5)).toBe(5)
    expect(clampSplit(120)).toBe(95)
    expect(clampSplit(50)).toBe(50)
  })
})
