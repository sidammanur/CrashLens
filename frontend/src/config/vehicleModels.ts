import { modelSource, type ModelSource } from '../lib/vehicleModel'

/** How the replay draws each vehicle type of backend/crashlens/vehicle_types.yaml: a model file under public/models/
 * (licences in public/models/LICENSES.md) or "procedural" (a low-poly shape from lib/vehicleModel.ts). Presentation
 * only: the type's dimensions stay in the backend config. backend/tests/test_vehicles.py fails if a type has no entry
 * here. */
export const VEHICLE_MODELS: Record<string, string> = {
  compact_sedan: 'kenney/sedan.glb', // Kenney Car Kit 3.1, CC0
  suv: 'kenney/suv.glb', // Kenney Car Kit 3.1, CC0
  pickup: 'kenney/truck.glb', // Kenney Car Kit 3.1 'truck' (a pickup), CC0
  van: 'kenney/van.glb', // Kenney Car Kit 3.1, CC0
  box_truck: 'kenney/delivery.glb', // Kenney Car Kit 3.1 'delivery' (a box truck), CC0
  semi_tractor: 'procedural',
  semi_trailer: 'procedural',
  bus: 'procedural',
  motorcycle: 'procedural',
}

/** Where to get a type's shape (an unknown type gets the procedural fallback). */
export function modelFor(typeId: string): ModelSource {
  return modelSource(VEHICLE_MODELS[typeId])
}
