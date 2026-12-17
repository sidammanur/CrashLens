import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Scene, Vehicle } from '../types'
import { resetMissingModelWarnings, speedLabel, vehicleLook, warnMissingModel } from './vehicleLook'

// Every scene the repo ships: the three README samples (ground truth) and the bundled demo case.
const samples = import.meta.glob<Scene>('../../../samples/*/truth.json', { eager: true, import: 'default' })
const demo = import.meta.glob<Scene>('../../../backend/fixtures/*/scene.json', { eager: true, import: 'default' })
const scenes = Object.entries({ ...samples, ...demo })

const vehicle = (type: string, kinds: (string | undefined)[]): Vehicle => ({
  id: 'B', type, size: [4.5, 1.8],
  track: kinds.map((kind, i) => ({ t: i, x: 0, y: i, heading: Math.PI / 2, speed: 5, sigma: 0.3, kind })),
} as unknown as Vehicle)

afterEach(() => { vi.restoreAllMocks(); resetMissingModelWarnings() })

describe('vehicleLook', () => {
  it('draws a type with a model file as that model, measured or not', () => {
    const v = vehicle('compact_sedan', [undefined, 'assumed', 'measured'])
    expect(vehicleLook(v, 0)).toEqual({ shape: 'model', url: '/models/crashlens/sedan.glb', ghost: false, unreliable: false })
    // an assumed (not visible) position keeps the vehicle's shape, drawn as a ghost: never a box
    expect(vehicleLook(v, 1)).toEqual({ shape: 'model', url: '/models/crashlens/sedan.glb', ghost: true, unreliable: false })
  })

  it('maps legacy type ids (car, truck) to their models', () => {
    expect(vehicleLook(vehicle('car', [undefined]), 0)).toMatchObject({ shape: 'model', url: '/models/crashlens/sedan.glb' })
    expect(vehicleLook(vehicle('truck', [undefined]), 0)).toMatchObject({ shape: 'model', url: '/models/crashlens/pickup.glb' })
  })

  it('draws a type with no model as a silhouette, never a box', () => {
    expect(vehicleLook(vehicle('hovercraft', [undefined]), 0)).toEqual({ shape: 'silhouette', ghost: false, unreliable: false })
  })

  it('is not a ghost after the impact (the modelled slide is labelled separately)', () => {
    expect(vehicleLook(vehicle('suv', ['assumed', 'assumed']), 1, 0.5).ghost).toBe(false)
  })
})

describe('the shipped sample cases render every vehicle with its model', () => {
  it('has scenes to check', () => expect(scenes.length).toBeGreaterThanOrEqual(4))
  it.each(scenes)('%s', (_path, scene) => {
    for (const v of scene.vehicles) {
      for (const p of v.track) {
        const look = vehicleLook(v, p.t, scene.impact?.t)
        expect(look.shape, `${v.id} (${v.type}) at t=${p.t}`).toBe('model')
      }
    }
  })
})

describe('warnMissingModel', () => {
  it('names the type once per type', () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    warnMissingModel('hovercraft')
    warnMissingModel('hovercraft')
    warnMissingModel('bus')
    expect(warn).toHaveBeenCalledTimes(2)
    expect(String(warn.mock.calls[0][0])).toMatch(/no 3D model for vehicle type "hovercraft"/)
    expect(String(warn.mock.calls[0][0])).toMatch(/no entry in src\/config\/vehicleModels.ts/)
    expect(String(warn.mock.calls[1][0])).toMatch(/"bus".*marked "procedural"/)
  })
})

describe('physically implausible ("unreliable") moments', () => {
  it('draw the vehicle as a ghost, flagged unreliable', () => {
    const v = vehicle('van', ['measured', 'unreliable', 'measured'])
    expect(vehicleLook(v, 1)).toMatchObject({ shape: 'model', ghost: true, unreliable: true })
    expect(vehicleLook(v, 0)).toMatchObject({ ghost: false, unreliable: false })
  })

  it('label the speed as unreliable instead of showing it', () => {
    const v = vehicle('van', ['measured', 'unreliable', 'measured'])
    expect(speedLabel(v, 1)).toBe('B · speed unreliable here')
    expect(speedLabel(v, 0)).toBe('B · 11 mph')
  })
})
