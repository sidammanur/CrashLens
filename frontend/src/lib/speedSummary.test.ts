import { describe, expect, it } from 'vitest'
import type { Vehicle } from '../types'
import { speedSummary } from './speedSummary'

const v = (id: 'A' | 'B', kinds: ('measured' | 'interpolated' | 'assumed')[], speed = 18.8): Vehicle =>
  ({ id, type: 'compact_sedan', size: [4.5, 1.8], color: '',
     track: kinds.map((kind, i) => ({ t: 4 + i * 0.1, x: 0, y: 0, heading: 0, speed, sigma: 0.3, kind })) }) as unknown as Vehicle

describe('speedSummary (the speeds-before-impact panel, in plain words)', () => {
  it('reads like a sentence, with no "interpolated" or "short-gap" jargon', () => {
    const lines = speedSummary([v('A', Array(11).fill('measured')), v('B', Array(11).fill('interpolated'))], 5)
    expect(lines).toEqual([
      'A: 42 mph at 4.7 s, seen in the video',
      'B: 42 mph at 4.7 s, across a brief gap in the video',
    ])
    expect(lines.join(' ')).not.toMatch(/interpolat|short-gap|filled-in/i)
  })
  it('says plainly when a speed could not be measured, and why', () => {
    expect(speedSummary([v('A', Array(11).fill('assumed')), v('B', Array(11).fill('assumed'))], 5)).toEqual([
      "A: not measured in the last second (the camera car's own motion was lost)",
      'B: not measured in the last second (out of view)',
    ])
  })
})
