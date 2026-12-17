import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Landing } from './Landing'

const SAMPLE_FRAMES = {
  case_id: 'x', fps: 10, impact_t: 5,
  frames: [{ t: 0, b: [0.4, 0.4, 0.5, 0.5], bMph: 22.4, aMph: 31.0, signal: 'green' }],
}

/** installed: the bundled sample cases the backend lists */
const serve = (installed: string[]) =>
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url) => {
    const u = String(url)
    if (u.endsWith('/cases'))
      return new Response(JSON.stringify(installed.map((case_id) => ({ case_id, evidence_sha256: 'a', received_at: '2026-11-21T15:02:11Z', location_type: 'intersection_signal', user_vehicle: 'A', sample: true }))), { status: 200 })
    if (u.includes('/landing/samples/')) return new Response(JSON.stringify(SAMPLE_FRAMES), { status: 200 })
    return new Response('{"detail":"no"}', { status: 404 })
  })

afterEach(() => vi.restoreAllMocks())

describe('Landing', () => {
  it('hero: a text-only proof pill, the serif headline with its italic accent line, and the two actions', async () => {
    serve(['demo-left-turn'])
    render(<Landing />)
    expect(screen.getByText(/VALIDATED ON/)).toHaveTextContent('VALIDATED ON · KITTI · ARGOVERSE 2')
    const h1 = screen.getByRole('heading', { level: 1 })
    expect(h1).toHaveTextContent('Dashcam footage, measured.')
    expect(h1.querySelector('.accent-italic')).toHaveTextContent('measured.')
    expect(screen.getByText('Detect. Reconstruct. Explain.')).toHaveClass('font-mono')
    expect(screen.getAllByRole('link', { name: /Analyze a video/ })[0]).toHaveAttribute('href', '?page=analyze')
    expect((await screen.findAllByRole('link', { name: /Explore a sample case/ }))[0]).toHaveAttribute('href', '?case=demo-left-turn')
  })

  it('hero media: a sample switcher, measurement chips from our own analysis, and the "runs on" facts', async () => {
    serve(['demo-left-turn'])
    render(<Landing />)
    const switcher = screen.getByRole('radiogroup', { name: 'Sample scenario' })
    expect(within(switcher).getAllByRole('radio').map((r) => r.textContent)).toEqual(['Left turn', 'Red light', 'Rear-end'])
    expect(await screen.findByLabelText('B 22 mph')).toBeInTheDocument()
    fireEvent.click(within(switcher).getByRole('radio', { name: 'Red light' }))
    await waitFor(() => expect(screen.getByTestId('hero-video')).toHaveAttribute('src', '/landing/samples/red-light.mp4'))
    for (const fact of ['Your computer', 'Local only', 'Videos never uploaded', 'Source on GitHub']) expect(screen.getByText(fact)).toBeInTheDocument()
  })

  it('how it works: inputs, reconstruction with the rules engine and uncertainty, outputs', () => {
    serve([])
    render(<Landing />)
    const how = screen.getByRole('region', { name: /From one video/ })
    for (const t of ['Inputs', 'Reconstruction', 'Rules engine', 'Uncertainty', 'Outputs']) expect(within(how).getAllByText(t).length).toBeGreaterThan(0)
  })

  it('validation: only real numbers, each precisely labelled and linked to the README results', () => {
    serve([])
    render(<Landing />)
    const band = screen.getByRole('region', { name: /Measured/ })
    const cards = within(band).getAllByRole('link')
    expect(cards.length).toBeGreaterThanOrEqual(3)
    for (const c of cards) expect(c).toHaveAttribute('href', expect.stringContaining('README.md#'))
    expect(band).toHaveTextContent('0.28%')
    expect(band).toHaveTextContent('3,200')
    expect(band).toHaveTextContent('13%')
  })

  it('what it checks: numbered rows with statutes in mono; choosing a row switches the image panel', () => {
    serve(['demo-left-turn', 'demo-red-light', 'demo-rear-end'])
    render(<Landing />)
    const rows = screen.getAllByRole('button', { pressed: false }).concat(screen.getAllByRole('button', { pressed: true }))
    expect(rows.length).toBeGreaterThanOrEqual(4)
    fireEvent.click(screen.getByRole('button', { name: /Following distance/ }))
    expect(screen.getByRole('button', { name: /Following distance/ })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByRole('img', { name: /car ahead/i })).toHaveAttribute('src', '/landing/renders/rear-end.jpg')
    expect(screen.getByText('§ 545.062')).toHaveClass('font-mono')
  })

  it('crash types, what sets it apart, trust strip, FAQ and the closing panel are all there', () => {
    serve([])
    render(<Landing />)
    const types = screen.getByRole('region', { name: /Same engine/ })
    expect(within(types).getAllByRole('listitem')).toHaveLength(5)
    const why = screen.getByRole('region', { name: /What sets it apart/ })
    expect(within(why).getAllByRole('listitem')).toHaveLength(4)
    expect(screen.getByRole('link', { name: /Credits & licenses/ })).toHaveAttribute('href', '?page=credits')
    const faq = screen.getByRole('region', { name: /Accuracy, privacy/ })
    expect(within(faq).getAllByRole('button')).toHaveLength(6)
    expect(screen.getByRole('region', { name: /Less guessing/ })).toHaveTextContent('Bring one dashcam clip.')
  })

  it('never offers a sample that is not installed, and never requests one', async () => {
    const fetch = serve([])
    render(<Landing />)
    await new Promise((r) => setTimeout(r, 0))
    expect(screen.queryByRole('link', { name: /Explore a sample case/ })).toBeNull()
    expect(fetch.mock.calls.some(([u]) => String(u).includes('/cases/demo-'))).toBe(false)
  })
})
