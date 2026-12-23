import { describe, expect, it } from 'vitest'
import { STATE_TEXT } from '../lib/signals'
import tokens from './tokens.json'

const c = tokens.color
const lum = (hex: string) => {
  const v = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((x) => (x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4))
  return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
}
const ratio = (a: string, b: string) => { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05) }

describe('the tokens: every text color passes WCAG AA (4.5:1) on the page and on panels', () => {
  const text = { ink: c.ink, ink2: c.ink2, ink3: c.ink3, accentText: c.accentText, bad: c.bad, carA: c.carA }
  for (const [name, fg] of Object.entries(text)) {
    it(`${name} on page and panel`, () => {
      expect(ratio(fg, c.page)).toBeGreaterThanOrEqual(4.5)
      expect(ratio(fg, c.panel)).toBeGreaterThanOrEqual(4.5)
    })
  }
  it('dark text on the light primary button and on the accent', () => {
    expect(ratio(c.page, c.ink)).toBeGreaterThanOrEqual(4.5)
    expect(ratio(c.page, c.accent)).toBeGreaterThanOrEqual(4.5)
  })
  it.each(Object.entries(STATE_TEXT))('light state "%s" as text on a panel', (_, col) => expect(ratio(col, c.panel)).toBeGreaterThanOrEqual(4.5))
})
