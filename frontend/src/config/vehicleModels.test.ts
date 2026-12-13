import { describe, expect, it } from 'vitest'
import { SCENE_MODELS, VEHICLE_MODELS, modelFor } from './vehicleModels'

describe('vehicle models (frontend presentation of vehicle_types.yaml)', () => {
  it('maps every type to a model file that exists, or to the procedural fallback', () => {
    const files = new Set(Object.keys(import.meta.glob('../../public/models/**/*.glb')).map((k) => k.replace('../../public/models/', '')))
    expect(files.size).toBeGreaterThan(0)
    for (const [id, model] of Object.entries(VEHICLE_MODELS)) {
      if (model === 'procedural') continue
      expect(files.has(model), `${id}: ${model}`).toBe(true)
    }
  })

  it('gives the model for a type id, and the fallback for an unknown one', () => {
    expect(modelFor('compact_sedan')).toEqual({ kind: 'gltf', url: '/models/crashlens/sedan.glb' })
    expect(modelFor('bus')).toEqual({ kind: 'gltf', url: '/models/crashlens/bus.glb' })
    expect(modelFor('hovercraft')).toEqual({ kind: 'procedural' })
  })
})

describe('the replay has a model for every road user and piece of road furniture', () => {
  it('maps every vehicle type and every other class to a model file, none procedural', () => {
    for (const [id, model] of Object.entries({ ...VEHICLE_MODELS, ...SCENE_MODELS })) expect(model, id).toMatch(/^crashlens\/.+\.glb$/)
    for (const k of ['pedestrian', 'bicycle_rider', 'cone', 'signal_head', 'stop_sign', 'yield_sign']) expect(SCENE_MODELS).toHaveProperty(k)
  })
})
