import { describe, expect, it } from 'vitest'
import { verdictDisplay, WIDE_RANGE } from './verdictDisplay'

describe('verdictDisplay: a big number never implies more certainty than the verdict has', () => {
  it('normal confidence and a narrow range: one percentage', () => {
    const d = verdictDisplay({ A: 0.09, B: 0.91 }, { A: [0.05, 0.13], B: [0.87, 0.95] }, [])
    expect(d).toMatchObject({ kind: 'single', lead: 'B', big: '91', unit: '%', aria: 'Driver B: 91% responsible' })
    expect(d.footnote).toMatch(/Normal confidence/)
    expect(d.footnote).toMatch(/87–95 %/)
  })

  it('low confidence: the range, with the reason', () => {
    const d = verdictDisplay({ A: 0, B: 1 }, { A: [0, 0.5], B: [0.5, 1] }, ["B's light was inferred"])
    expect(d).toMatchObject({ kind: 'range', lead: 'B', big: '50–100', unit: '%', aria: 'Driver B: 50 to 100% responsible, low confidence' })
    expect(d.footnote).toMatch(/^Low confidence/)
  })

  it('normal confidence but a wide range: still the range', () => {
    expect(WIDE_RANGE).toBe(0.2)
    const d = verdictDisplay({ A: 0.3, B: 0.7 }, { A: [0.15, 0.45], B: [0.55, 0.85] }, [])
    expect(d).toMatchObject({ kind: 'range', big: '55–85' })
    expect(d.footnote).toMatch(/^Wide range/)
  })

  it('low confidence with no range: a softened state, not a number', () => {
    const d = verdictDisplay({ A: 0.1, B: 0.9 }, null, ['weak evidence'])
    expect(d).toMatchObject({ kind: 'likely', big: 'likely responsible', unit: '' })
    expect(d.aria).toBe('Driver B: likely responsible, low confidence')
  })

  it('an even split says so; no split says there is no verdict', () => {
    expect(verdictDisplay({ A: 0.5, B: 0.5 }, { A: [0.45, 0.55], B: [0.45, 0.55] }, [])).toMatchObject({ kind: 'single', lead: null, big: '50', aria: 'Shared equally: 50% each' })
    expect(verdictDisplay(null, null, [])).toMatchObject({ kind: 'none' })
  })
})
