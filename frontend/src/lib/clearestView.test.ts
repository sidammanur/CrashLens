import { describe, expect, it } from 'vitest'
import { clearestView } from './clearestView'
import type { DetFrame } from '../types'

const box = (track: number, w: number) => ({ track, cls: 'car', bbox: [0, 0, w, w] as [number, number, number, number], conf: 0.9, state: null })
const frames: DetFrame[] = [
  { i: 0, t: 0, objects: [box(7, 10)] },
  { i: 1, t: 0.1, objects: [box(7, 30), box(3, 90)] },
  { i: 2, t: 0.2, objects: [box(7, 20)] },
  { i: 3, t: 0.3, objects: [box(7, 80)] }, // at the crash: never chosen
]

describe('the clearest view of the other car before the crash', () => {
  it('is its largest box before the cutoff, ignoring other tracks', () => {
    expect(clearestView(frames, 7, 3)).toEqual({ frame: 1, bbox: [0, 0, 30, 30] })
  })
  it('is null when the track has no box before the crash', () => expect(clearestView(frames, 9, 3)).toBeNull())
})
