import { VEHICLE_MODELS, modelFor } from '../config/vehicleModels'
import type { Vehicle } from '../types'
import { mph } from './format'
import { firstSeen, kindAt, poseAt, preImpactReading } from './track'
import { normalizeType } from './vehicleTypes'

/** How the replay draws a vehicle at time t: its model file, or (no model for the type) a smooth generic silhouette;
 * a ghost (translucent, same shape) while its position is assumed, i.e. not visible in the video, before the impact.
 * There is no box: a missing model is a silhouette, a missing measurement is a ghost of the vehicle's own shape. */
export type VehicleLook =
  | { shape: 'model'; url: string; ghost: boolean; unreliable: boolean }
  | { shape: 'silhouette'; ghost: boolean; unreliable: boolean }

export function vehicleLook(vehicle: Vehicle, t: number, impactT?: number): VehicleLook {
  const kind = kindAt(vehicle.track, t)
  const before = impactT === undefined || t < impactT
  // A physically implausible moment (speed, acceleration or a jump no vehicle of this type can do) is drawn like an
  // assumed one: its position isn't trustworthy either.
  const unreliable = kind === 'unreliable' && before
  const ghost = (kind === 'assumed' && before) || unreliable
  const src = modelFor(normalizeType(vehicle.type))
  return src.kind === 'gltf' ? { shape: 'model', url: src.url, ghost, unreliable } : { shape: 'silhouette', ghost, unreliable }
}

/** The vehicle's label in the replay and its tooltip. Never shows an assumed or implausible speed as a reading. */
export function vehicleLabel(vehicle: Vehicle, t: number, impactT?: number): { text: string; title: string } {
  const look = vehicleLook(vehicle, t, impactT)
  const id = vehicle.id
  if (look.unreliable)
    return { text: `${id} · speed unreliable here`,
             title: 'The reconstructed motion here is physically implausible for this vehicle type; it is not used for any finding.' }
  if (look.ghost) {
    // The camera car is always in the video; what can be missing is the measurement of its own motion.
    const unseen = id === 'A' ? 'own motion not measured' : 'not visible'
    const seenWord = id === 'A' ? 'measured from' : 'first seen at'
    const seenAt = firstSeen(vehicle.track)
    return { text: `${id} · ${unseen}${seenAt !== null && t < seenAt ? ` · ${seenWord} t = ${seenAt.toFixed(1)} s` : ''}`,
             title: 'Position assumed: the car is not visible in the video here (lane-following prior)' }
  }
  if (impactT !== undefined && t >= impactT) {
    const pre = preImpactReading(vehicle.track, impactT)
    return { text: `${id} · ${pre ? `${mph(pre.speed)} mph before impact` : 'speed before impact not measured'}`,
             title: 'Last measured (or short-gap) speed at least 0.3 s before contact. After the impact the motion shown is a modelled slide to rest, not measured.' }
  }
  return { text: `${id} · ${mph(poseAt(vehicle.track, t).speed)} mph`, title: 'Speed at the current replay time' }
}

export const speedLabel = (vehicle: Vehicle, t: number, impactT?: number): string => vehicleLabel(vehicle, t, impactT).text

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
