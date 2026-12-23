import { describe, expect, it } from 'vitest'
// @ts-expect-error: the Tailwind config is plain JS without types
import config from '../../tailwind.config.js'
import { STATE_TEXT } from './signals'

const road = (config as { theme: { extend: { colors: { road: Record<string, string> } } } }).theme.extend.colors.road
const lum = (hex: string) => {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
}
const ratio = (a: string, b: string) => { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05) }

describe('the road palette passes WCAG AA (4.5:1 for text)', () => {
  it.each([
    ['text on the page', road.ink, road.page],
    ['secondary text on the page', road.ink2, road.page],
    ['dark text on the yellow button', road.ink, road.yellow],
    ['page-colored text on asphalt', road.page, road.asphalt],
    ['car A blue as text on the page', road.a, road.page],
    ['car B vermilion as text on the page', road.b, road.page],
  ])('%s', (_, fg, bg) => expect(ratio(fg, bg)).toBeGreaterThanOrEqual(4.5))
})

describe('light states as text on the asphalt panel pass AA', () => {
  it.each(Object.entries(STATE_TEXT))('%s', (_, c) => expect(ratio(c, road.asphalt)).toBeGreaterThanOrEqual(4.5))
})
