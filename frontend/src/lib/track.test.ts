import { describe, expect, it } from 'vitest'
import { angleDelta, poseAt, signalStateAt, signalYaw, toThree } from './track'
import type { TrackSample } from '../types'

const s = (t: number, x: number, y: number, heading = 0, speed = 10, sigma = 1): TrackSample => ({
  t, x, y, heading, speed, sigma,
})

describe('poseAt', () => {
  const track = [s(0, 0, 0, 0, 10, 1), s(1, 10, 20, 1, 20, 3), s(2, 10, 40, 1, 20, 3)]

  it('interpolates linearly between the surrounding samples', () => {
    const p = poseAt(track, 0.25)
    expect(p.x).toBeCloseTo(2.5)
    expect(p.y).toBeCloseTo(5)
    expect(p.heading).toBeCloseTo(0.25)
    expect(p.speed).toBeCloseTo(12.5)
    expect(p.sigma).toBeCloseTo(1.5)
    expect(poseAt(track, 1.5).y).toBeCloseTo(30)
  })

  it('returns exact samples on sample times', () => {
    expect(poseAt(track, 1)).toMatchObject({ x: 10, y: 20 })
  })

  it('clamps before the first and after the last sample', () => {
    expect(poseAt(track, -5)).toMatchObject({ x: 0, y: 0 })
    expect(poseAt(track, 99)).toMatchObject({ x: 10, y: 40 })
  })

  it('takes the short way around the circle for headings', () => {
    const wrap = [s(0, 0, 0, 3.0), s(1, 0, 0, -3.0)]
    const mid = poseAt(wrap, 0.5).heading
    // short way crosses PI (about 3.14), not 0
    expect(Math.abs(Math.cos(mid) + 1)).toBeLessThan(1e-3)
    expect(angleDelta(3.0, -3.0)).toBeCloseTo(2 * Math.PI - 6.0)
  })

  it('rejects an empty track', () => {
    expect(() => poseAt([], 0)).toThrow()
  })
})

describe('signalStateAt', () => {
  const states = [{ t: 0, s: 'green' as const }, { t: 3, s: 'yellow' as const }, { t: 5, s: 'red' as const }]
  it('is a step function', () => {
    expect(signalStateAt(states, 0)).toBe('green')
    expect(signalStateAt(states, 2.99)).toBe('green')
    expect(signalStateAt(states, 3)).toBe('yellow')
    expect(signalStateAt(states, 9)).toBe('red')
    expect(signalStateAt([], 1)).toBe('unknown')
  })
})

describe('toThree', () => {
  it('maps scene (x east, y north) to (x, h, -y)', () => {
    expect(toThree(3, 4, 1)).toEqual([3, 1, -4])
  })
})

describe('signalYaw', () => {
  // Lamp face is local +z; after yaw φ it points to three (sin φ, 0, cos φ) = scene (sin φ, −cos φ).
  const face = (heading: number) => {
    const phi = signalYaw(heading)
    return [Math.sin(phi), -Math.cos(phi)]
  }
  it('faces a northbound driver toward the south', () => {
    const [x, y] = face(Math.PI / 2)
    expect(x).toBeCloseTo(0)
    expect(y).toBeCloseTo(-1)
  })
  it('faces a southbound driver toward the north', () => {
    const [x, y] = face(-Math.PI / 2)
    expect(x).toBeCloseTo(0)
    expect(y).toBeCloseTo(1)
  })
  it('faces an eastbound driver toward the west', () => {
    const [x, y] = face(0)
    expect(x).toBeCloseTo(-1)
    expect(y).toBeCloseTo(0)
  })
})
