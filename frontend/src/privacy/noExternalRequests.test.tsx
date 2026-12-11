/**
 * Opening CrashLens (and a case) contacts no outside server: fonts are bundled, every request goes to the app's
 * own API (/api/...). Two checks: a static scan of index.html, the styles and the code for anything the browser would
 * load from another origin, and a runtime check that every request made while opening a case is relative.
 * Plain <a href="https://..."> links (the statute and Credits links) are allowed: the browser only follows them
 * when the user clicks.
 */
import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../App'
import { rememberCase } from '../lib/route'

vi.mock('../components/ReplayCanvas', () => ({ ReplayCanvas: () => <div data-testid="replay" /> }))

const html = import.meta.glob('/index.html', { query: '?raw', import: 'default', eager: true }) as Record<string, string>
const code = import.meta.glob(['/src/**/*.{ts,tsx,css}', '!/src/**/*.test.{ts,tsx}'], {
  query: '?raw', import: 'default', eager: true,
}) as Record<string, string>

/** What a page would load from another origin: <link>/<script>/<img>/<iframe>/<source>/<video> src or href, CSS url()
 * and @import, fetch/XHR/WebSocket/EventSource/sendBeacon/import() of an absolute URL. */
const LOADS = [
  /<(link|script|img|iframe|source|video|audio)\b[^>]*\b(src|href)\s*=\s*["']?(https?:)?\/\//i,
  /url\(\s*["']?(https?:)?\/\//i,
  /@import\s+(url\()?\s*["']?(https?:)?\/\//i,
  /\b(fetch|new\s+WebSocket|new\s+EventSource|sendBeacon|import)\s*\(\s*["'`](https?|wss?):\/\//i,
  /\.open\(\s*["'`]\w+["'`]\s*,\s*["'`]https?:\/\//i,
]

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

describe('no requests to other servers', () => {
  afterEach(() => vi.restoreAllMocks())

  it('index.html, the styles and the code load nothing from another origin', () => {
    expect(Object.keys(html)).toEqual(['/index.html'])
    expect(Object.keys(code).length).toBeGreaterThan(40)
    const bad = Object.entries({ ...html, ...code }).flatMap(([path, src]) =>
      LOADS.filter((rx) => rx.test(src)).map((rx) => `${path}: ${rx}`),
    )
    expect(bad).toEqual([])
    expect(html['/index.html']).not.toMatch(/fonts\.googleapis|fonts\.gstatic/)
  })

  it("opening a case only calls the app's own API", async () => {
    const urls: string[] = []
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      urls.push(url)
      if (url.endsWith('/verdict'))
        return json({ case_id: 'c', evidence_sha256: 'x', status: 'ok', user_vehicle: 'A', split: { A: 0.1, B: 0.9 },
          split_range: null, scores: { A: 0, B: 1 }, fired_rules: [], facts: [], recovery: null, disputes: [],
          narrative: null, disclaimer: 'x' })  // prettier-ignore
      if (url.endsWith('/scene'))
        return json({ case_id: 'c', evidence_sha256: 'x', fps: 10, duration_s: 7, clip_offset_s: 0,
          road: { template: 'intersection_signal_4way' }, signals: [], vehicles: [], impact: { t: 5 } })  // prettier-ignore
      if (url.endsWith('/cases/c'))
        return json({ case_id: 'c', evidence_sha256: 'x', received_at: '2026-11-21T15:02:11Z',
          location_type: 'intersection_signal', user_vehicle: 'A', sample: true })  // prettier-ignore
      return json({ detail: 'not available' }, 404)
    })
    const xhrOpen = vi.spyOn(XMLHttpRequest.prototype, 'open')
    window.history.replaceState({}, '', '/?case=c')
    rememberCase('c')
    render(<App />)
    await screen.findByText('B 90%')
    expect(urls.length).toBeGreaterThan(2)
    expect(urls.filter((u) => !u.startsWith('/api/'))).toEqual([])
    expect(xhrOpen).not.toHaveBeenCalled()
  })
})
