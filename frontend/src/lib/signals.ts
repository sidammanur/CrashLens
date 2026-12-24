import { signalStateAt } from './track'
import type { Signal, SignalState } from '../types'

/** Lamp / HUD colour for each signal state (shared by the 3D heads, the HUD and the timeline strip). */
export const STATE_COLOR: Record<SignalState, string> = {
  red: '#c8352b', yellow: '#d9a404', green: '#1f9d55', green_arrow: '#1f9d55', unknown: '#8d877b',
}

/** The same states as text on the asphalt panel: lighter tints that pass WCAG AA there (lib/roadColors.test.ts). */
export const STATE_TEXT: Record<SignalState, string> = {
  red: '#FF8A80', yellow: '#FFD54F', green: '#6EE7A0', green_arrow: '#6EE7A0', unknown: '#B7BCC0',
}

export interface HudSignal { id: string; faces: string; state: SignalState; inferred: boolean }

/** The signal status bar's rows: only lights that were seen at some point (a road whose lights were never readable
 * gets no bar), each with its state at t; "(inferred)" only beside a colour that is shown, never beside "not seen yet". */
export function hudSignals(signals: readonly Signal[], inferred: readonly string[], t: number): HudSignal[] {
  return signals
    .filter((s) => s.states.some((x) => x.s !== 'unknown'))
    .map((s) => {
      const state = signalStateAt(s.states, t)
      return { id: s.id, faces: s.faces, state, inferred: state !== 'unknown' && inferred.includes(s.id) }
    })
}

/** The rows the viewer's overlay shows: a light appears only once it has been seen (brief sections 1 and 5). */
export function seenHudSignals(signals: readonly Signal[], inferred: readonly string[], t: number): HudSignal[] {
  return hudSignals(signals, inferred, t).filter((r) => r.state !== 'unknown')
}
