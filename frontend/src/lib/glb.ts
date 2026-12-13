/** Minimal reader for binary glTF (.glb) files: enough to check that a model file is valid and not empty (used by the
 * model tests; the replay itself loads models with three's GLTFLoader). */

export interface GltfJson {
  asset?: { version?: string }
  meshes?: { primitives: { attributes: Record<string, number> }[] }[]
  accessors?: { count: number; bufferView?: number }[]
  bufferViews?: { buffer: number; byteOffset?: number; byteLength: number }[]
  images?: { uri?: string; bufferView?: number }[]
}

export interface Glb {
  json: GltfJson
  binLength: number
}

const MAGIC = 0x46546c67 // "glTF"
const JSON_CHUNK = 0x4e4f534a // "JSON"
const BIN_CHUNK = 0x004e4942 // "BIN\0"

export function readGlb(bytes: Uint8Array): Glb {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
  if (bytes.byteLength < 20 || view.getUint32(0, true) !== MAGIC) throw new Error('not a GLB file')
  if (view.getUint32(4, true) !== 2) throw new Error(`not a GLB 2.0 file (version ${view.getUint32(4, true)})`)
  let off = 12
  let json: GltfJson | null = null
  let binLength = 0
  while (off + 8 <= bytes.byteLength) {
    const len = view.getUint32(off, true)
    const type = view.getUint32(off + 4, true)
    const body = bytes.subarray(off + 8, off + 8 + len)
    if (type === JSON_CHUNK) json = JSON.parse(new TextDecoder().decode(body)) as GltfJson
    else if (type === BIN_CHUNK) binLength = len
    off += 8 + len
  }
  if (!json) throw new Error('not a GLB file (no JSON chunk)')
  return { json, binLength }
}

/** Why a model would render as nothing, if anything: no meshes, a primitive with no vertices, buffer data out of range. */
export function glbProblems({ json, binLength }: Glb): string[] {
  const out: string[] = []
  const meshes = json.meshes ?? []
  if (meshes.length === 0) out.push('no meshes')
  meshes.forEach((m, i) =>
    m.primitives.forEach((p, j) => {
      const acc = json.accessors?.[p.attributes.POSITION]
      if (!acc || acc.count === 0) out.push(`mesh ${i} primitive ${j} has no vertices`)
    }),
  )
  for (const [k, bv] of (json.bufferViews ?? []).entries()) {
    if (bv.buffer === 0 && (bv.byteOffset ?? 0) + bv.byteLength > binLength) out.push(`buffer view ${k} runs past the binary chunk`)
  }
  return out
}
