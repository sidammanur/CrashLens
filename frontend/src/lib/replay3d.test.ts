import { describe, expect, it } from 'vitest'
import type { TrackSample } from '../types'
import {
  NEUTRAL_PAINT, brakeLightsOn, lensLit, otherOpacity, paintColor, smoothedHeading, wheelAngle,
} from './replay3d'

const track = (speeds: number[], headings?: number[], kinds?: TrackSample['kind'][]): TrackSample[] => {
  let y = 0
  return speeds.map((v, i) => {
    if (i) y += speeds[i - 1] * 0.1
    return { t: i / 10, x: 0, y, heading: headings?.[i] ?? Math.PI / 2, speed: v, sigma: 0.3, kind: kinds?.[i] ?? 'measured' }
  })
}

describe('paintColor', () => {
  it('uses the sampled colour, neutral grey when uncertain', () => {
    expect(paintColor('#c82828')).toBe('#c82828')
    expect(paintColor(null)).toBe(NEUTRAL_PAINT)
    expect(paintColor(undefined)).toBe(NEUTRAL_PAINT)
    expect(paintColor('not a colour')).toBe(NEUTRAL_PAINT)
  })
})

describe('wheelAngle', () => {
  it('turns by distance travelled over the wheel radius, the same whatever the playback path', () => {
    const tr = track([10, 10, 10, 10, 10])
    expect(wheelAngle(tr, 0.4, 0.33)).toBeCloseTo(4 / 0.33, 2) // 4 m in 0.4 s
    expect(wheelAngle(tr, 0.2, 0.33)).toBeCloseTo(2 / 0.33, 2)
    expect(wheelAngle(tr, 0, 0.33)).toBe(0)
  })
})

describe('smoothedHeading', () => {
  it('removes frame-to-frame heading jitter but follows a real turn', () => {
    const jitter = [0, 0.05, -0.05, 0.05, -0.05, 0.05, -0.05, 0.05, -0.05, 0].map((d) => Math.PI / 2 + d)
    const tr = track(Array(10).fill(10), jitter)
    expect(Math.abs(smoothedHeading(tr, 0.5) - Math.PI / 2)).toBeLessThan(0.02)
    const turn = track(Array(20).fill(8), Array.from({ length: 20 }, (_, i) => Math.PI / 2 + (i >= 10 ? 1.2 : 0)))
    expect(smoothedHeading(turn, 1.9)).toBeCloseTo(Math.PI / 2 + 1.2, 1)
  })
})

describe('brakeLightsOn', () => {
  it('is lit from the measured braking onset until the impact, never without a measured onset', () => {
    expect(brakeLightsOn(undefined, 5, 4.5)).toBe(false)
    expect(brakeLightsOn(4.2, 5, 4.1)).toBe(false)
    expect(brakeLightsOn(4.2, 5, 4.5)).toBe(true)
    expect(brakeLightsOn(4.2, 5, 5.5)).toBe(false) // the slide after contact is modelled
  })
})

describe('otherOpacity', () => {
  const seen = (n: number) => track(Array(n).fill(5))
  it('draws other road users neutral and slightly faded, fainter when briefly tracked or far', () => {
    expect(otherOpacity(seen(30), 1.5, 20)).toBeCloseTo(0.8, 2)
    expect(otherOpacity(seen(6), 0.3, 20)).toBeLessThan(0.8) // seen for 0.6 s
    expect(otherOpacity(seen(30), 1.5, 90)).toBeLessThan(0.5) // 90 m away
  })
  it('hides a road user outside the time it was seen', () => {
    expect(otherOpacity(seen(30), 9, 20)).toBe(0)
  })
})

describe('lensLit', () => {
  it('lights the lens for the state, the arrow for a green arrow', () => {
    expect(lensLit('red', 'lens_red')).toBe(true)
    expect(lensLit('red', 'lens_green')).toBe(false)
    expect(lensLit('green_arrow', 'lens_arrow')).toBe(true)
    expect(lensLit('green_arrow', 'lens_green')).toBe(false)
    expect(lensLit('unknown', 'lens_red')).toBe(false)
  })
})
