/** The words rules (docs/redesign/kit/MASTER_PROMPT.md, part 5) on every source string: no em dashes, none of the
 * banned words. Comments are skipped; they aren't shown. */
import { describe, expect, it } from 'vitest'

const BANNED = ['seamless', 'powerful', 'robust', 'leverage', 'insights', 'comprehensive', 'evidence-based', 'designed to', 'ensures',
  'allows you to', "whether you're", 'under the hood']
const sources = {
  ...(import.meta.glob('../components/**/*.tsx', { query: '?raw', import: 'default', eager: true }) as Record<string, string>),
  ...(import.meta.glob('../lib/**/*.ts', { query: '?raw', import: 'default', eager: true }) as Record<string, string>),
}
const code = (s: string) => s.replace(/\{?\/\*[\s\S]*?\*\/\}?/g, '').replace(/(^|[^:])\/\/[^\n]*/g, '$1')
const files = Object.entries(sources).filter(([p]) => !p.includes('.test.'))

describe('the words rules', () => {
  it('reads the sources', () => expect(files.length).toBeGreaterThan(50))
  it('no em dashes', () => {
    expect(files.filter(([, s]) => code(s).includes('—')).map(([p]) => p)).toEqual([])
  })
  it('none of the banned words', () => {
    const hits = files.flatMap(([p, s]) => BANNED.filter((w) => new RegExp(`(?<![a-z])${w}(?![a-z])`, 'i').test(code(s))).map((w) => `${p}: ${w}`))
    expect(hits).toEqual([])
  })
})
