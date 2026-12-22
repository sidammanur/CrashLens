import { asset } from './asset'
/** How each vehicle type is drawn: a CC0 model file (public/models/, see LICENSES.md) or, for types no CC0 kit we
 * use covers, a low-poly shape built here. Scene convention: front along +X, width along Z, height Y, origin on the
 * ground under the footprint centre. */

export type ModelSource = { kind: 'gltf'; url: string } | { kind: 'procedural' }

/** A model path from config/vehicleModels.ts -> where to get the shape. */
export function modelSource(model: string | undefined): ModelSource {
  if (!model || model === 'procedural' || model === 'box') return { kind: 'procedural' }
  return { kind: 'gltf', url: asset(`/models/${model}`) }
}

/** Scale for a Kenney model (front +Z, width X, height Y), applied before turning it +90 deg about Y so its front
 * points along +X: model z -> scene length, model x -> scene width. Returns [sx, sy, sz] in the model's axes. */
export function fitScale(bbox: { x: number; y: number; z: number }, length: number, width: number, height: number): [number, number, number] {
  return [length / bbox.z, height / bbox.y, width / bbox.x]
}

export type PartRole = 'body' | 'cab' | 'trailer' | 'glass' | 'dark' | 'rider' | 'wheel'
export interface Part {
  role: PartRole
  pos: [number, number, number] // centre (x along the vehicle, y up, z across)
  size: [number, number, number]
}

const box = (role: PartRole, x0: number, x1: number, y0: number, y1: number, w: number): Part => ({
  role, pos: [(x0 + x1) / 2, (y0 + y1) / 2, 0], size: [x1 - x0, y1 - y0, w],
})

/** A wheel: a cylinder of radius size[0] / 2 and width size[2], axle across the vehicle (drawn round, not a box). */
const wheel = (x: number, z: number, r: number, w: number): Part => ({ role: 'wheel', pos: [x, r, z], size: [2 * r, 2 * r, w] })

function wheels(xs: number[], W: number, r: number): Part[] {
  return xs.flatMap((x) => [-1, 1].map((s) => wheel(x, s * (W / 2 - 0.2), r, 0.4)))
}

/** Shapes for the types drawn in code (rounded and with round wheels when drawn, see Car.tsx Silhouette): semi tractor, semi with trailer (tractor + trailer as the ONE rectangle the
 * reconstruction uses; the trailer box sits behind the cab, overlapping at the fifth wheel), bus, motorcycle.
 * Assumptions: proportions of typical vehicles, not any make. */
export function proceduralParts(typeId: string, L: number, W: number, H: number): Part[] {
  const front = L / 2
  const rear = -L / 2
  switch (typeId) {
    case 'semi_trailer': {
      const tractorL = Math.min(6.5, L * 0.35)
      const cabL = 2.6
      return [
        box('cab', front - cabL, front, 0.5, H * 0.85, W),
        box('glass', front - 0.15, front + 0.0, H * 0.5, H * 0.78, W * 0.9),
        box('dark', front - tractorL, front - cabL, 0.45, 1.1, W * 0.9), // chassis + fifth wheel
        box('trailer', rear, front - tractorL + 1.6, 1.1, H, W), // 1.6 m overlap over the fifth wheel
        ...wheels([front - 1.0, front - tractorL + 1.2, rear + 1.5, rear + 2.8], W, 0.5),
      ]
    }
    case 'semi_tractor': {
      const cabL = Math.min(2.6, L * 0.45)
      return [
        box('cab', front - cabL, front, 0.5, H, W),
        box('glass', front - 0.15, front, H * 0.55, H * 0.9, W * 0.9),
        box('dark', rear, front - cabL, 0.45, 1.1, W * 0.9),
        ...wheels([front - 1.0, rear + 1.2], W, 0.5),
      ]
    }
    case 'bus':
      return [
        box('body', rear, front, 0.3, H, W * 0.96),
        box('glass', rear + 0.6, front, H * 0.55, H * 0.85, W),
        ...wheels([front - 2.4, rear + 3.0], W, 0.5),
      ]
    case 'motorcycle':
      return [
        box('body', rear + 0.4, front - 0.4, 0.35, 0.85, W * 0.35),
        wheel(front - 0.3, 0, 0.3, W * 0.2),
        wheel(rear + 0.3, 0, 0.3, W * 0.2),
        box('dark', front - 0.55, front - 0.45, 0.85, 1.0, W), // handlebar
        box('rider', -0.35, 0.25, 0.85, H, W * 0.55),
      ]
    default: { // any other type without a model: a plain low-poly car shape
      return [
        box('body', rear, front, 0.3, Math.max(0.9, H * 0.55), W),
        box('glass', rear + L * 0.2, front - L * 0.25, Math.max(0.9, H * 0.55), H, W * 0.86),
        ...wheels([front - L * 0.18, rear + L * 0.18], W, 0.33),
      ]
    }
  }
}
