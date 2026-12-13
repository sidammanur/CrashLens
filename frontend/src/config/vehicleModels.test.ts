import { describe, expect, it } from 'vitest'
import { VEHICLE_MODELS, modelFor } from './vehicleModels'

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
    expect(modelFor('compact_sedan')).toEqual({ kind: 'gltf', url: '/models/kenney/sedan.glb' })
    expect(modelFor('bus')).toEqual({ kind: 'procedural' })
    expect(modelFor('hovercraft')).toEqual({ kind: 'procedural' })
  })
})
