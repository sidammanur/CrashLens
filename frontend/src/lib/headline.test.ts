import { describe, expect, it } from 'vitest'
import { headline, shortResult } from './headline'

const r = { A: [0, 0.2], B: [0.8, 1] } as never
describe('the result headline, by outcome', () => {
  it('one driver, normal confidence', () => expect(headline({ A: 0, B: 1 }, r, 'normal')).toMatchObject({ lead: 'Mostly ', accent: 'driver B', range: '80–100%' }))
  it('one driver, low confidence', () => expect(headline({ A: 0, B: 1 }, r, 'low')).toMatchObject({ lead: 'Probably ', accent: 'driver B' }))
  it('shared', () => expect(headline({ A: 0.3, B: 0.7 }, null, 'normal')).toMatchObject({ lead: 'Both drivers, ', accent: 'more on B', shared: true }))
  it('evenly', () => expect(headline({ A: 0.5, B: 0.5 }, null, 'normal')).toMatchObject({ lead: 'Both drivers, ', accent: 'evenly' }))
  it('no verdict', () => expect(headline(null, null, null)).toMatchObject({ lead: 'No verdict', none: true }))
  it('short lines for lists', () => {
    expect(shortResult({ A: 0, B: 1 }, r)).toBe('B, 80–100%')
    expect(shortResult(null, null)).toBe('No verdict')
  })
})

describe('why there is no verdict', () => {
  it('reads like the samples export', async () => {
    const { noVerdictReason } = await import('./headline')
    expect(noVerdictReason([])).toBe('No rule had enough measured evidence to apply.')
    expect(noVerdictReason([{ type: 'lane_change', value: { entry_note: "never fully inside the other car's lane (x)" } }]))
      .toBe("B was never measured fully inside A's lane, so the cut-in couldn't be established.")
  })
})
