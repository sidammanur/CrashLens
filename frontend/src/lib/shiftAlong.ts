import type { Scene } from '../types'

/** A copy of the scene with one vehicle moved `meters` back along its own heading (negative: forward). The hero uses it
 * to show the oncoming car at the gap the visitor chose; the facts and the verdict come from the engine, not from this. */
export function shiftAlong(scene: Scene, id: 'A' | 'B', meters: number): Scene {
  return {
    ...scene,
    vehicles: scene.vehicles.map((v) => v.id !== id ? v : {
      ...v,
      track: v.track.map((p) => ({ ...p, x: p.x - meters * Math.cos(p.heading), y: p.y - meters * Math.sin(p.heading) })),
    }),
  }
}
