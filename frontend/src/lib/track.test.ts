import { describe, expect, it } from 'vitest'
import { angleDelta, firstSeen, kindAt, kindRuns, poseAt, preImpactReading, preImpactSpeed, signalStateAt, signalYaw, toThree } from './track'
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

// 2.1: coordinate conventions through to the 3D viewer. A mirror bug here would silently put the other vehicle
// in the wrong lane and flip fault. Scene: x east (right of a northbound car), y north, heading = atan2(vy, vx);
// three.js: toThree = [x, height, -y], models face local +x (blender/export_models.py), rotation.y = heading.
describe('coordinate conventions (scene -> 3D viewer)', () => {
  it('a car heading north faces scene +y, and a heading-south car faces scene -y', async () => {
    const { Object3D, Vector3 } = await import('three')
    const car = new Object3D()
    const [x, , z] = toThree(1.83, 0)
    car.position.set(x, 0, z)
    car.rotation.y = Math.PI / 2
    car.updateMatrixWorld()
    const nose = new Vector3(1, 0, 0).applyMatrix4(car.matrixWorld)
    expect(nose.x).toBeCloseTo(1.83)
    expect(-nose.z).toBeCloseTo(1) // one metre north of the centre
    const b = new Object3D()
    b.rotation.y = -Math.PI / 2
    const f = new Vector3(1, 0, 0).applyQuaternion(b.quaternion)
    expect(-f.z).toBeCloseTo(-1)
  })

  it("the driver-A view puts scene x < A's x on the left of the picture and larger x on the right", async () => {
    const { PerspectiveCamera, Vector3 } = await import('three')
    const cam = new PerspectiveCamera(60, 16 / 9, 0.1, 500)
    const p = { x: 1.83, y: 0, heading: Math.PI / 2 } // exactly as CameraRig sets the driver view
    cam.up.set(0, 1, 0)
    cam.position.set(...toThree(p.x, p.y, 1.2))
    cam.lookAt(new Vector3(...toThree(p.x + Math.cos(p.heading) * 20, p.y + Math.sin(p.heading) * 20, 1.2)))
    cam.updateMatrixWorld()
    const oncomingLane = new Vector3(...toThree(-1.83, 20)).project(cam)
    const rightLane = new Vector3(...toThree(5.49, 20)).project(cam)
    expect(oncomingLane.x).toBeLessThan(0)
    expect(rightLane.x).toBeGreaterThan(0)
  })
})

describe('pre-impact speed', () => {
  it('reads the speed 0.3 s before contact, not the modelled slide after it', () => {
    const tr = [s(0, 0, 0, 0, 15), s(4.7, 0, 70, 0, 15), s(5.0, 0, 74, 0, 14), s(6, 0, 76, 0, 0)]
    expect(preImpactSpeed(tr, 5.0)).toBeCloseTo(15)
    expect(poseAt(tr, 6).speed).toBe(0)
  })
})

describe('sample kinds (T-01)', () => {
  const k = (t: number, kind: TrackSample['kind']): TrackSample => ({ ...s(t, 0, t), kind })
  const track = [k(0, 'assumed'), k(1, 'assumed'), k(2, 'measured'), k(3, 'interpolated'), k(4, 'measured'), k(5, 'assumed')]

  it('finds when a late vehicle is first seen', () => {
    expect(firstSeen(track)).toBe(2)
    expect(firstSeen([s(0, 0, 0), s(1, 0, 1)])).toBeNull() // scenes without sample types
    expect(firstSeen([k(0, 'measured')])).toBeNull() // seen from the start
  })

  it('splits a trail into runs by kind that share their end points', () => {
    const runs = kindRuns(track)
    expect(runs.map((r) => r.kind)).toEqual(['assumed', 'measured', 'interpolated', 'measured', 'assumed'])
    expect(runs[0].samples.map((p) => p.t)).toEqual([0, 1, 2])
    expect(runs[2].samples.map((p) => p.t)).toEqual([3, 4])
  })

  it('reads the kind at a time', () => {
    expect(kindAt(track, 0.5)).toBe('assumed')
    expect(kindAt(track, 2.5)).toBe('measured')
    expect(kindAt([s(0, 0, 0)], 0)).toBeUndefined()
  })
})

describe('preImpactReading (T-01: never an assumed speed shown as measured)', () => {
  const k = (t: number, speed: number, kind: TrackSample['kind']): TrackSample => ({ ...s(t, 0, t, 0, speed), kind })
  it('uses the last measured or short-gap sample at or before 0.3 s before contact', () => {
    const tr = [k(4.0, 10, 'measured'), k(4.5, 12, 'interpolated'), k(4.7, 18, 'assumed'), k(5.0, 18, 'assumed')]
    expect(preImpactReading(tr, 5.0)).toEqual({ speed: 12, t: 4.5, kind: 'interpolated' })
  })
  it('is null when nothing usable is within 1 s of contact', () => {
    const tr = [k(3.5, 10, 'measured'), k(4.2, 18, 'assumed'), k(5.0, 18, 'assumed')]
    expect(preImpactReading(tr, 5.0)).toBeNull()
  })
  it('falls back to the 0.3 s pose for scenes without sample types', () => {
    const tr = [s(4.0, 0, 0, 0, 10), s(5.0, 0, 0, 0, 20)]
    expect(preImpactReading(tr, 5.0)?.speed).toBeCloseTo(17)
  })
})

describe('preImpactReading skips physically implausible samples', () => {
  it('reads the last measured speed before the unreliable stretch', () => {
    const track = [0, 0.1, 0.2, 0.3, 0.4, 0.5].map((t, i) => ({
      t, x: 0, y: t * 10, heading: 0, speed: i >= 3 ? 119 : 10, sigma: 0.3,
      kind: (i >= 3 ? 'unreliable' : 'measured') as 'unreliable' | 'measured',
    }))
    expect(preImpactReading(track, 0.8)).toMatchObject({ speed: 10, t: 0.2 })
  })
})
