import { describe, expect, it } from 'vitest'
import type { Signal } from '../types'
import { hudSignals, seenHudSignals } from './signals'

const sig = (id: string, faces: 'A' | 'B', states: [number, string][]): Signal =>
  ({ id, faces, pos: [0, 0], states: states.map(([t, s]) => ({ t, s })) }) as unknown as Signal

describe('hudSignals (the signal status bar)', () => {
  it('shows nothing when no light was ever seen (a road with no readable signals)', () => {
    expect(hudSignals([sig('SA', 'A', [[0, 'unknown']]), sig('SB', 'B', [[0, 'unknown']])], ['SB'], 2)).toEqual([])
  })
  it('never marks "not seen yet" as inferred: "(inferred)" goes only with a shown colour', () => {
    const s = [sig('SA', 'A', [[0, 'unknown'], [3.5, 'green']]), sig('SB', 'B', [[0, 'unknown'], [3.5, 'green']])]
    expect(hudSignals(s, ['SB'], 1)).toEqual([
      { id: 'SA', faces: 'A', state: 'unknown', inferred: false },
      { id: 'SB', faces: 'B', state: 'unknown', inferred: false },
    ])
    expect(hudSignals(s, ['SB'], 4).find((h) => h.faces === 'B')).toEqual({ id: 'SB', faces: 'B', state: 'green', inferred: true })
  })
  it('the overlay drops a light until it has been seen', () => {
    const s = [sig('SA', 'A', [[0, 'unknown'], [3, 'red']]), sig('SB', 'B', [[0, 'green']])]
    expect(seenHudSignals(s, [], 1).map((h) => h.faces)).toEqual(['B'])
    expect(seenHudSignals(s, [], 4).map((h) => h.faces)).toEqual(['A', 'B'])
  })
})
