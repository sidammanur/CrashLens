import { useEffect, useState } from 'react'
import { api } from '../api'
import { STATIC } from './asset'
import type { VehicleTypeInfo } from '../types'

/** Legacy type ids (scenes and cases saved before the type list) -> current ids. Mirrors vehicles._LEGACY. */
export const LEGACY_TYPE: Record<string, string> = {
  car: 'compact_sedan', suv_pickup: 'suv', semi: 'semi_trailer', truck: 'pickup',
}

export const normalizeType = (id: string | null | undefined): string => (id ? LEGACY_TYPE[id] ?? id : 'compact_sedan')

let cache: Promise<VehicleTypeInfo[]> | null = null

/** The vehicle types from the backend config (fetched once). Empty until loaded or on error. */
export function useVehicleTypes(): VehicleTypeInfo[] {
  const [types, setTypes] = useState<VehicleTypeInfo[]>([])
  useEffect(() => {
    let alive = true
    // the static site has no API: the viewer falls back to its built-in labels, as it does when the API is down
    cache ??= STATIC ? Promise.resolve([]) : api.vehicleTypes().then((t) => (Array.isArray(t) ? t : [])).catch(() => { cache = null; return [] })
    void cache.then((t) => { if (alive) setTypes(t) })
    return () => { alive = false }
  }, [])
  return types
}

/** Test hook: forget the cached list. */
export const resetVehicleTypesCache = () => { cache = null }
