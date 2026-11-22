import type { SignalState } from '../types'

/** Lamp / HUD colour for each signal state (shared by the 3D heads, the HUD and the timeline strip). */
export const STATE_COLOR: Record<SignalState, string> = {
  red: '#c8352b', yellow: '#d9a404', green: '#1f9d55', green_arrow: '#1f9d55', unknown: '#8d877b',
}
