import type { SignalState } from '../types'

/** Lamp / HUD colour for each signal state (shared by the 3D heads, the HUD and the timeline strip). */
export const STATE_COLOR: Record<SignalState, string> = {
  red: '#ff3b30', yellow: '#ffcc00', green: '#22e07a', green_arrow: '#22e07a', unknown: '#64748b',
}
