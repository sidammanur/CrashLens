import { render, screen, within } from '@testing-library/react'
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

vi.mock('./viewer/SampleViewer', () => ({ SampleViewer: () => <div role="region" aria-label="Sample viewer">viewer</div> }))

describe('Landing', () => {
  it('hero: proof pill, the serif headline with its italic accent, the subline and the two actions', () => {
    serve([])
    render(<Landing />)
    expect(screen.getByText('Validated on KITTI · Argoverse 2')).toBeInTheDocument()
    const h1 = screen.getByRole('heading', { level: 1 })
    expect(h1).toHaveTextContent('Dashcam footage, quantified.')
    expect(h1.querySelector('.accent-italic')).toHaveTextContent('quantified.')
    expect(screen.getByText(/Rebuilds the crash in 3D, measures speeds and gaps, and shows which Texas traffic laws apply, with every number traced to a frame\./)).toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: /Analyze a video/ })[0]).toHaveAttribute('href', '?page=analyze')
    expect(screen.getByRole('link', { name: /See it on a sample/ })).toHaveAttribute('href', '#samples')
  })

  it('the hero media is the sample viewer, with the four promises under it', () => {
    serve([])
    render(<Landing />)
    const hero = screen.getByRole('region', { name: 'CrashLens' })
    expect(within(hero).getByRole('region', { name: 'Sample viewer' })).toBeInTheDocument()
    const chips = within(hero).getByRole('list', { name: 'Promises' })
    expect(within(chips).getAllByRole('listitem').map((li) => li.textContent?.replace('●', ''))).toEqual(
      ['Runs on your computer', 'Videos never uploaded', 'Open source', 'Not legal advice'])
  })

  it('no thesis block, no dashed // 0X section rules, no demo windows that duplicate the viewer', () => {
    serve([])
    render(<Landing />)
    expect(screen.queryByRole('region', { name: 'Thesis' })).toBeNull()
    expect(screen.queryByText(/^\/\/ 0\d/)).toBeNull()
    expect(screen.queryByText('Show me what happened.')).toBeNull()
  })

  it('validation: four stat cards of real numbers, worse cases beside best, each with a blunt footnote', () => {
    serve([])
    render(<Landing />)
    const band = screen.getByRole('region', { name: 'Validation' })
    expect(within(band).getByRole('heading', { level: 2 })).toHaveTextContent('Measured, not guessed.')
    const cards = within(band).getAllByRole('group')
    expect(cards).toHaveLength(4)
    for (const c of cards) expect(c.querySelector('[data-footnote]')?.textContent?.length).toBeGreaterThan(40)
    expect(band).toHaveTextContent('13 %')
    expect(band).toHaveTextContent('20–36 %') // automatic corners beside the true calibration
    expect(band).toHaveTextContent('0.28 %')
    expect(band).toHaveTextContent('1.5 %') // before the rule audit
    expect(band).toHaveTextContent('3,200')
    expect(within(band).getByRole('link', { name: /Full results/ })).toHaveAttribute('href', expect.stringContaining('README.md#'))
  })

  it('what it checks, limits, FAQ and the closing panel (rebuilt after the checkpoint)', () => {
    serve([])
    render(<Landing />)
    const checks = screen.getByRole('region', { name: 'What it checks' })
    expect(within(checks).getByText('§ 545.152')).toHaveClass('font-mono')
    const limits = screen.getByRole('region', { name: 'Limits' })
    for (const l of ['Texas', 'two vehicles', 'forward-facing', 'calibration', 'not legal advice']) expect(limits).toHaveTextContent(new RegExp(l, 'i'))
    expect(within(screen.getByRole('region', { name: 'FAQ' })).getAllByRole('button')).toHaveLength(6)
    expect(screen.getByRole('region', { name: 'Next step' })).toHaveTextContent('Less guessing. More evidence.')
  })


})
