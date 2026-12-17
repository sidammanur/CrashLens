import { describe, expect, it } from 'vitest'
import { fitScale, modelSource, proceduralParts } from './vehicleModel'

describe('modelSource', () => {
  it('maps a config model to a file under /models/ or a procedural shape', () => {
    expect(modelSource('kenney/sedan.glb')).toEqual({ kind: 'gltf', url: '/models/kenney/sedan.glb' })
    expect(modelSource('procedural')).toEqual({ kind: 'procedural' })
    expect(modelSource(undefined)).toEqual({ kind: 'procedural' })
  })
})

describe('fitScale', () => {
  it('scales a Kenney model (front +Z, width X, height Y) to the type: length along X after the turn', () => {
    // a 1.5 wide, 1.45 tall, 2.55 long model -> 4.5 x 1.8 x 1.45 m
    const [sx, sy, sz] = fitScale({ x: 1.5, y: 1.45, z: 2.55 }, 4.5, 1.8, 1.45)
    expect(sx * 2.55).toBeCloseTo(4.5) // model z becomes scene length after the +90 deg turn about Y
    expect(sz * 1.5).toBeCloseTo(1.8)
    expect(sy * 1.45).toBeCloseTo(1.45)
  })
})

describe('proceduralParts', () => {
  const extent = (parts: ReturnType<typeof proceduralParts>) => {
    const xs = parts.flatMap((p) => [p.pos[0] - p.size[0] / 2, p.pos[0] + p.size[0] / 2])
    const zs = parts.flatMap((p) => [p.pos[2] - p.size[2] / 2, p.pos[2] + p.size[2] / 2])
    const ys = parts.flatMap((p) => [p.pos[1] + p.size[1] / 2])
    return { l: Math.max(...xs) - Math.min(...xs), w: Math.max(...zs) - Math.min(...zs), h: Math.max(...ys) }
  }

  it.each([
    ['semi_trailer', 21, 2.59, 4.1],
    ['semi_tractor', 6.5, 2.59, 4.0],
    ['bus', 12.2, 2.59, 3.2],
    ['motorcycle', 2.2, 0.8, 1.2],
  ])('%s fills its footprint and height', (id, L, W, H) => {
    const e = extent(proceduralParts(id, L, W, H))
    expect(e.l).toBeCloseTo(L, 1)
    expect(e.w).toBeLessThanOrEqual(W + 1e-6)
    expect(e.w).toBeGreaterThan(W * 0.5)
    expect(e.h).toBeCloseTo(H, 1)
  })

  it('draws the semi with trailer as a cab ahead of a separate trailer box', () => {
    const parts = proceduralParts('semi_trailer', 21, 2.59, 4.1)
    const trailer = parts.find((p) => p.role === 'trailer')!
    const cab = parts.find((p) => p.role === 'cab')!
    expect(trailer.pos[0] + trailer.size[0] / 2).toBeLessThan(cab.pos[0] - cab.size[0] / 2 + 1.7) // fifth-wheel overlap
    expect(cab.pos[0]).toBeGreaterThan(trailer.pos[0])
  })
})

describe('silhouettes (types without a model file)', () => {
  it.each(['semi_trailer', 'semi_tractor', 'bus', 'motorcycle', 'anything_else'])('%s has wheels, not wheel boxes', (id) => {
    const parts = proceduralParts(id, 6, 2, 2)
    expect(parts.filter((p) => p.role === 'wheel').length).toBeGreaterThanOrEqual(2)
    expect(parts.some((p) => p.role === 'dark' && Math.abs(p.size[0] - p.size[1]) < 1e-9)).toBe(false) // no square "wheels"
  })
})
