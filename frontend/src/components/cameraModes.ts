import type { CameraMode } from '../store'

export const CAMERA_MODES: { id: CameraMode; label: string }[] = [
  { id: 'top', label: 'Top-down' },
  { id: 'driverA', label: 'Driver A' },
  { id: 'driverB', label: 'Driver B' },
  { id: 'orbit', label: 'Orbit' },
]
