import { describe, expect, it } from 'vitest'
import { asset, home } from './asset'

describe('asset', () => {
  it('prefixes the base (/ in tests, /CrashLens/ on Pages)', () => {
    expect(asset('/samples/index.json')).toBe('/samples/index.json')
    expect(asset('models/car.glb')).toBe('/models/car.glb')
    expect(home('#faq')).toBe('/#faq')
  })
})

// The Pages site lives under /CrashLens/: a bare "/samples/..." would load from sidammanur.github.io/samples and 404.
describe('public files are always loaded through asset()', () => {
  const sources = import.meta.glob<string>(['../**/*.{ts,tsx,css}', '!../**/*.test.{ts,tsx}'],
    { query: '?raw', import: 'default', eager: true })
  // a quote or backtick, then /samples /models /hdri /landing /fonts, or a root-relative /# link
  const BARE = /(?<!asset\()(['"`])\/(samples|models|hdri|landing|fonts|#)/
  const comment = (line: string) => /^\s*(\*|\/\/|\/\*)/.test(line)

  it('has no bare root-relative paths', () => {
    expect(Object.keys(sources).length).toBeGreaterThan(20)
    const hits = Object.entries(sources).flatMap(([file, text]) =>
      text.split('\n').flatMap((line, i) => (!comment(line) && BARE.test(line) ? [`${file}:${i + 1}: ${line.trim()}`] : [])))
    expect(hits).toEqual([])
  })

  it('index.html uses %BASE_URL% (Vite rewrites only its own entry script)', () => {
    const html = Object.values(import.meta.glob<string>('../../index.html', { query: '?raw', import: 'default', eager: true }))[0]
    expect(html).toBeTruthy()
    expect(html).not.toMatch(/(href|src|content)="\/(?!\/|src\/main\.tsx")/)
  })
})
