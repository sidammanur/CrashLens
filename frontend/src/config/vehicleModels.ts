import { modelSource, type ModelSource } from '../lib/vehicleModel'
import { asset } from '../lib/asset'

/** How the replay draws each vehicle type of backend/crashlens/vehicle_types.yaml: a model file under public/models/
 * (licences in public/models/LICENSES.md). The set in public/models/crashlens/ is built by
 * blender/build_replay_models.py in one style (the project's own work, CC0). Presentation only: the type's dimensions
 * stay in the backend config. backend/tests/test_vehicles.py fails if a type has no entry here. */
export const VEHICLE_MODELS: Record<string, string> = {
  compact_sedan: 'crashlens/sedan.glb',
  suv: 'crashlens/suv.glb',
  pickup: 'crashlens/pickup.glb',
  van: 'crashlens/van.glb',
  box_truck: 'crashlens/box_truck.glb',
  semi_tractor: 'crashlens/semi_tractor.glb',
  semi_trailer: 'crashlens/semi_trailer.glb',
  bus: 'crashlens/bus.glb',
  motorcycle: 'crashlens/motorcycle.glb',
}

/** Models for everything else in the scene: other road users that aren't a vehicle type (pedestrians; a bicycle
 * with rider, used once the detector keeps bicycles), and road furniture. */
export const SCENE_MODELS: Record<string, string> = {
  pedestrian: 'crashlens/pedestrian.glb',
  bicycle_rider: 'crashlens/bicycle_rider.glb',
  cone: 'crashlens/cone.glb',
  signal_head: 'crashlens/signal_head.glb',
  stop_sign: 'crashlens/stop_sign.glb',
  yield_sign: 'crashlens/yield_sign.glb',
}

/** Where to get a type's shape (an unknown type gets the procedural fallback silhouette). */
export function modelFor(typeId: string): ModelSource {
  return modelSource(VEHICLE_MODELS[typeId] ?? SCENE_MODELS[typeId])
}

/** URL of a scene model (pedestrian, signal head, signs). */
export const sceneModelUrl = (key: string): string => asset(`/models/${SCENE_MODELS[key]}`)
