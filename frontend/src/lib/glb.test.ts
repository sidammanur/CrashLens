import { describe, expect, it } from 'vitest'
import { VEHICLE_MODELS } from '../config/vehicleModels'
import { glbProblems, readGlb } from './glb'

// Node's fs, loaded at run time (the app's tsconfig has no Node types; this only runs under vitest).
type Fs = { readFile(p: URL): Promise<Uint8Array>; access(p: URL): Promise<void> }
const fsModule = 'node:fs/promises'
const fs = async (): Promise<Fs> => (await import(/* @vite-ignore */ fsModule)) as Fs

const here = import.meta.url // through a variable: Vite rewrites new URL(..., import.meta.url) literals
const mapped = [...new Set(Object.values(VEHICLE_MODELS).filter((m) => m !== 'procedural'))]

describe('every mapped vehicle model file', () => {
  it.each(mapped)('%s exists, parses as glTF 2.0 and has geometry', async (model) => {
    const url = new URL('../../public/models/' + model, here)
    const bytes = await (await fs()).readFile(url)
    expect(bytes.byteLength).toBeGreaterThan(1000)
    const glb = readGlb(bytes)
    expect(glb.json.asset?.version).toBe('2.0')
    expect(glbProblems(glb)).toEqual([])
    for (const img of glb.json.images ?? []) {
      if (img.uri) await (await fs()).access(new URL(img.uri, url)) // external textures sit next to the model
    }
  })
})

describe('readGlb / glbProblems', () => {
  it('rejects a file that is not a GLB', () => {
    expect(() => readGlb(new Uint8Array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]))).toThrow(/not a GLB/)
  })

  it('reports a model with no meshes or with empty geometry', () => {
    expect(glbProblems({ json: { asset: { version: '2.0' } }, binLength: 0 })).toContain('no meshes')
    const empty = {
      asset: { version: '2.0' },
      meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }],
      accessors: [{ count: 0 }],
    }
    expect(glbProblems({ json: empty, binLength: 0 })).toContain('mesh 0 primitive 0 has no vertices')
  })
})
