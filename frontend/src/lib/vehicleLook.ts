import { VEHICLE_MODELS, modelFor } from '../config/vehicleModels'
import type { Vehicle } from '../types'
import { kindAt } from './track'
import { normalizeType } from './vehicleTypes'

/** How the replay draws a vehicle at time t: its model file, or (no model for the type) a smooth generic silhouette;
 * a ghost (translucent, same shape) while its position is assumed, i.e. not visible in the video, before the impact.
 * There is no box: a missing model is a silhouette, a missing measurement is a ghost of the vehicle's own shape. */
export type VehicleLook = { shape: 'model'; url: string; ghost: boolean } | { shape: 'silhouette'; ghost: boolean }

export function vehicleLook(vehicle: Vehicle, t: number, impactT?: number): VehicleLook {
  const ghost = kindAt(vehicle.track, t) === 'assumed' && (impactT === undefined || t < impactT)
  const src = modelFor(normalizeType(vehicle.type))
  return src.kind === 'gltf' ? { shape: 'model', url: src.url, ghost } : { shape: 'silhouette', ghost }
}

const warned = new Set<string>()

/** Once per type: the replay is drawing a generic silhouette because the type has no model file. */
export function warnMissingModel(typeId: string, detail?: string): void {
  if (warned.has(typeId)) return
  detail ??= typeId in VEHICLE_MODELS
    ? 'marked "procedural" in src/config/vehicleModels.ts: no model file yet'
    : 'no entry in src/config/vehicleModels.ts'
  warned.add(typeId)
  console.warn(`CrashLens replay: no 3D model for vehicle type "${typeId}" (${detail}); drawing a generic silhouette.`)
}

/** Test hook. */
export const resetMissingModelWarnings = () => warned.clear()
