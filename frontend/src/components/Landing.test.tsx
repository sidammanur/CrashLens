import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Landing } from './Landing'

/** installed: the bundled sample cases the backend lists */
const serve = (installed: string[]) =>
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url) => {
    const u = String(url)
    if (u.endsWith('/cases'))
      return new Response(JSON.stringify(installed.map((case_id) => ({ case_id, evidence_sha256: 'a', received_at: '2026-11-21T15:02:11Z', location_type: 'intersection_signal', user_vehicle: 'A', sample: true }))), { status: 200 })
    return new Response('{"detail":"no"}', { status: 404 })
  })

afterEach(() => vi.restoreAllMocks())

describe('Landing ("Measured")', () => {
  it('hero: serif headline with its italic accent line, the three beats in mono, and the two actions', async () => {
    serve(['demo-left-turn'])
    render(<Landing />)
    const h1 = screen.getByRole('heading', { level: 1 })
    expect(h1).toHaveTextContent('Dashcam footage, measured.')
    expect(h1.querySelector('.accent-italic')).toHaveTextContent('measured.')
    expect(screen.getByText('DETECT · RECONSTRUCT · EXPLAIN')).toHaveClass('font-mono')
    expect(screen.getAllByRole('link', { name: /Analyze a video/ })[0]).toHaveAttribute('href', '?page=analyze')
    expect(await screen.findByRole('link', { name: 'VIEW A SAMPLE CASE' })).toHaveAttribute('href', '?case=demo-left-turn')
    expect(screen.getByRole('img', { name: /Top-down trace of the synthetic left-turn sample/ })).toBeInTheDocument()
  })

  it('sections start with a numbered mono marker', () => {
    serve([])
    render(<Landing />)
    for (const m of ['// 01 · THESIS', '// 02 · SYSTEM', '// 03 · DEMOS', '// 04 · VALIDATION', '// 05 · WHAT IT CHECKS', '// 06 · LIMITS', '// 07 · FAQ'])
      expect(screen.getByText(m)).toBeInTheDocument()
  })

  it('thesis: the honest story in short plain sentences', () => {
    serve([])
    render(<Landing />)
    const thesis = screen.getByRole('region', { name: 'Thesis' })
    expect(thesis).toHaveTextContent('A dashcam records what happened; it doesn’t measure it.')
    expect(thesis).toHaveTextContent('CrashLens measures it, and shows its work.')
  })

  it('three demo windows, each a plain request above a window titled like the app', async () => {
    serve([])
    render(<Landing />)
    expect(screen.getByText('Show me what happened.')).toBeInTheDocument()
    expect(screen.getByRole('figure', { name: 'crashlens · sample case · left turn · replay' })).toBeInTheDocument()
    expect(screen.getByText(/^Why is B/)).toBeInTheDocument()
    expect(screen.getByText('What if the light was yellow?')).toBeInTheDocument()
  })

  it('system, what it checks, limits, FAQ and the closing panel', () => {
    serve([])
    render(<Landing />)
    expect(screen.getByRole('region', { name: 'System' })).toHaveTextContent('Rules engine')
    const checks = screen.getByRole('region', { name: 'What it checks' })
    expect(within(checks).getByText('§ 545.152')).toHaveClass('font-mono')
    const limits = screen.getByRole('region', { name: 'Limits' })
    for (const l of ['Texas', 'two vehicles', 'forward-facing', 'calibration', 'not legal advice']) expect(limits).toHaveTextContent(new RegExp(l, 'i'))
    expect(within(screen.getByRole('region', { name: 'FAQ' })).getAllByRole('button')).toHaveLength(6)
    expect(screen.getByRole('region', { name: 'Next step' })).toHaveTextContent('Less guessing. More evidence.')
  })

  it('validation: every number is a measured row with a blunt footnote and its source; never rounded our way', () => {
    serve([])
    render(<Landing />)
    const band = screen.getByRole('region', { name: 'Validation' })
    const rows = within(band).getAllByRole('group')
    expect(rows.length).toBeGreaterThanOrEqual(6)
    for (const r of rows) {
      expect(within(r).getByText(/MEASURED|CITED/)).toBeInTheDocument()
      expect(within(r).getByRole('link', { name: /Source/ })).toHaveAttribute('href', expect.stringContaining('README.md#'))
    }
    // the automatic-calibration error is shown beside the best case, and the wrong-driver rate with its worse variants
    expect(band).toHaveTextContent('20.4')
    expect(band).toHaveTextContent('36.4')
    expect(band).toHaveTextContent('1.4 %')
    expect(band).toHaveTextContent('Every number on this page is measured, never estimated.')
  })

  it('never offers a sample that is not installed, and never requests one', async () => {
    const fetch = serve([])
    render(<Landing />)
    await new Promise((r) => setTimeout(r, 0))
    expect(screen.queryByRole('link', { name: 'VIEW A SAMPLE CASE' })).toBeNull()
    expect(fetch.mock.calls.some(([u]) => String(u).includes('/cases/demo-'))).toBe(false)
  })
})

describe('sample links', () => {
  it('remember the sample when clicked, so a fresh visit opens it instead of falling back to the landing', async () => {
    window.sessionStorage.clear()
    serve(['demo-left-turn'])
    render(<Landing />)
    const link = await screen.findByRole('link', { name: 'VIEW A SAMPLE CASE' })
    link.addEventListener('click', (e) => e.preventDefault()) // jsdom: no real navigation
    fireEvent.click(link)
    expect(JSON.parse(window.sessionStorage.getItem('crashlens.openedCases') ?? '[]')).toContain('demo-left-turn')
  })
})
