import { act, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useReplay } from '../../store'
import { SampleViewer } from './SampleViewer'

vi.mock('./ViewerReplay', () => ({ default: ({ mode }: { mode: string }) => <div data-testid="replay">replay:{mode}</div> }))

const SCENE = {
  case_id: 'sample-red-light', duration_s: 6.9, clip_offset_s: 0, fps: 30, evidence_sha256: 'x',
  road: { template: 'intersection_signal_4way', lanes_per_dir: 1, lane_width_m: 3.66, stop_line_offset_m: 7.5 },
  signals: [], vehicles: [{ id: 'A', type: 'sedan', track: [] }, { id: 'B', type: 'sedan', track: [] }],
  impact: { t: 5.04, pos: [0, 0], type: 'angle' },
}
const INDEX = { samples: [
  { slug: 'red-light', kind: 'synthetic', title: 'Cross traffic runs a red light', caption: 'B · 50–100 % · Ran a red light (§ 544.007)',
    case_id: 'sample-red-light', impact_t: 5.04, duration_s: 6.9, error: { b_rel_m: 1.609, t: 4.7 }, run: { click_noise_px: 1.5, seed: 1 } },
  { slug: 'left-turn', kind: 'synthetic', title: 'Left turn across oncoming traffic', caption: 'Insufficient evidence',
    case_id: 'sample-left-turn', impact_t: 5.04, duration_s: 6.9, error: { b_rel_m: 0.86, t: 4.7 }, run: { click_noise_px: 1.5, seed: 1 },
    abstain_note: 'Abstains: no rule had enough measured evidence to apply.' },
] }
const READINGS = { fps: 10, frames: [{ t: 5.0, b: [0.4, 0.4, 0.5, 0.5], aMph: 31.2, bMph: 18.4 }] }

function mockFetch(local: unknown | null) {
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input)
    const ok = (b: unknown) => new Response(JSON.stringify(b), { status: 200, headers: { 'Content-Type': 'application/json' } })
    if (url.endsWith('/samples/index.json')) return ok(INDEX)
    if (url.endsWith('/scene.json')) return ok(SCENE)
    if (url.endsWith('/readings.json')) return ok(READINGS)
    if (url.endsWith('/truth.json')) return ok({ paths: { B: [] }, error: { b_rel_m: 1.609, t: 4.7 } })
    if (url.endsWith('/local-samples')) return local ? ok(local) : new Response('{}', { status: 404 })
    if (url.endsWith('/api/cases')) return ok([{ case_id: 'sample-red-light', sample: true }])
    if (url.includes('/cases/') && url.endsWith('/scene')) return ok({ ...SCENE, case_id: 'real1', clip_offset_s: 3.2 })
    if (url.includes('/cases/')) return new Response('{}', { status: 404 })
    return new Response('{}', { status: 404 })
  }))
}

const motion = (reduce: boolean) =>
  vi.stubGlobal('matchMedia', (q: string) => ({ matches: reduce && q.includes('reduce'), media: q, addEventListener() {}, removeEventListener() {} }))

beforeEach(() => {
  useReplay.setState({ t: 0, duration: 0, playing: false, speed: 1 })
  motion(true)
  // jsdom has no media playback
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => undefined)
  vi.spyOn(HTMLMediaElement.prototype, 'play').mockImplementation(() => Promise.resolve())
})
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks() })

describe('SampleViewer', () => {
  it('opens in Compare on the first synthetic sample, with its caption and the four modes', async () => {
    mockFetch(null)
    render(<SampleViewer />)
    const modes = await screen.findByRole('radiogroup', { name: 'View' })
    expect(within(modes).getAllByRole('radio').map((r) => r.textContent)).toEqual(['Footage', 'Reconstruction', 'Compare', 'Truth'])
    expect(within(modes).getByRole('radio', { name: 'Compare' })).toBeChecked()
    expect(await screen.findByText('B · 50–100 % · Ran a red light (§ 544.007)')).toBeInTheDocument()
    expect(await screen.findByRole('slider', { name: /Split between the footage and the reconstruction/ })).toBeInTheDocument()
  })

  it('in a public build (no local samples) the Real group says where real footage is', async () => {
    mockFetch(null)
    render(<SampleViewer />)
    expect(await screen.findByText('Real-footage samples are available when you run CrashLens locally.')).toBeInTheDocument()
  })

  it('links to the full case only where it is installed', async () => {
    mockFetch(null)
    render(<SampleViewer />)
    expect(await screen.findByRole('link', { name: 'Open the full case →' })).toHaveAttribute('href', '?case=sample-red-light')
    fireEvent.click(screen.getByRole('radio', { name: 'Left turn across oncoming traffic' }))
    await screen.findByText('Insufficient evidence')
    expect(screen.queryByRole('link', { name: 'Open the full case →' })).toBeNull()
  })

  it('an abstaining sample says why, from the index', async () => {
    mockFetch(null)
    render(<SampleViewer initial="left-turn" />)
    expect(await screen.findByText('Abstains: no rule had enough measured evidence to apply.')).toBeInTheDocument()
  })

  it('switches samples from the picker', async () => {
    mockFetch(null)
    render(<SampleViewer />)
    fireEvent.click(await screen.findByRole('radio', { name: 'Left turn across oncoming traffic' }))
    expect(await screen.findByText('Insufficient evidence')).toBeInTheDocument()
  })

  it('a local real sample is listed, and has no Truth mode', async () => {
    mockFetch({ configured: true, samples: [
      { slug: 'rear', kind: 'real', title: 'Rear-end on a multi-lane road', case_id: 'real1', ready: true, caption: 'Insufficient evidence', impact_t: 5, duration_s: 6.9, clip_offset_s: 3.2 },
      { slug: 'cc1', kind: 'real', title: 'Carcrash 1', case_id: null, ready: false, reason: 'Waiting for the other vehicle (B)' },
    ] })
    render(<SampleViewer />)
    const real = await screen.findByRole('radio', { name: 'Rear-end on a multi-lane road' })
    expect(screen.getByRole('radio', { name: /Carcrash 1/ })).toBeDisabled()
    fireEvent.click(real)
    const modes = screen.getByRole('radiogroup', { name: 'View' })
    expect(within(modes).queryByRole('radio', { name: 'Truth' })).toBeNull()
  })

  it('the split divider moves with the keyboard', async () => {
    mockFetch(null)
    render(<SampleViewer />)
    const split = await screen.findByRole('slider', { name: /Split/ })
    const before = Number(split.getAttribute('aria-valuenow'))
    fireEvent.keyDown(split, { key: 'ArrowLeft' })
    expect(Number(split.getAttribute('aria-valuenow'))).toBeLessThan(before)
  })

  it('jumps to the impact, and the speed chips show what was measured there', async () => {
    mockFetch(null)
    render(<SampleViewer />)
    await screen.findByText('B · 50–100 % · Ran a red light (§ 544.007)')
    await act(async () => { fireEvent.click(await screen.findByRole('button', { name: 'Jump to impact' })) })
    expect(screen.getByText('5.0 s')).toBeInTheDocument()
    expect(screen.getAllByText(/31 mph/).length).toBeGreaterThan(0)
  })

  it('Truth mode shows the measured error, worded as what it is', async () => {
    mockFetch(null)
    render(<SampleViewer />)
    fireEvent.click(within(await screen.findByRole('radiogroup', { name: 'View' })).getByRole('radio', { name: 'Truth' }))
    expect(await screen.findByText(/B position error 1.6 m, 0.3 s before impact/)).toBeInTheDocument()
  })

  it('portrait (the landing hero on desktop): Compare stacks footage over the reconstruction; Footage shows the readings below', async () => {
    mockFetch(null)
    vi.stubGlobal('matchMedia', (q: string) => ({ matches: q.includes('reduce') || q.includes('min-width: 1024px'), media: q, addEventListener() {}, removeEventListener() {} }))
    render(<SampleViewer layout="portrait" />)
    expect(await screen.findByRole('region', { name: 'Sample viewer' })).toHaveAttribute('data-layout', 'portrait')
    await screen.findByText('B · 50–100 % · Ran a red light (§ 544.007)')
    expect(screen.queryByRole('slider', { name: /Split/ })).toBeNull() // stacked, not a side-by-side split
    expect(screen.getAllByText('Footage').length).toBeGreaterThan(1) // the mode button and the pane label
    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'View' })).getByRole('radio', { name: 'Footage' }))
    expect(await screen.findByRole('group', { name: 'Readings at this moment' })).toBeInTheDocument()
  })

  it('a public real-footage measurement demo: reconstruction only, no verdict, credited, linking to the original', async () => {
    const demo = { slug: 'pexels-1', kind: 'real', title: 'Highway driving', footage: false, demo: 'measurement',
      credit: { creator: 'Jane Doe', creator_url: 'https://www.pexels.com/@jane', url: 'https://www.pexels.com/video/1/' },
      case_id: null, duration_s: 6.9, impact_t: 0 }
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      const ok = (b: unknown) => new Response(JSON.stringify(b), { status: 200, headers: { 'Content-Type': 'application/json' } })
      if (url.endsWith('/samples/index.json')) return ok({ samples: [demo, ...INDEX.samples] })
      if (url.endsWith('/scene.json')) return ok(SCENE)
      return new Response('{}', { status: 404 })
    }))
    render(<SampleViewer initial="pexels-1" />)
    expect(await screen.findByText('Measurement demo: no crash. Shows speeds, lanes and vehicles CrashLens measures from real footage.')).toBeInTheDocument()
    const modes = screen.getByRole('radiogroup', { name: 'View' })
    expect(within(modes).getAllByRole('radio').map((r) => r.textContent)).toEqual(['Reconstruction'])
    expect(screen.getByRole('link', { name: 'Watch the original on Pexels ↗' })).toHaveAttribute('href', 'https://www.pexels.com/video/1/')
    expect(screen.getByRole('link', { name: 'Jane Doe' })).toHaveAttribute('href', 'https://www.pexels.com/@jane')
    expect(screen.queryByText(/Insufficient|B ·|%/)).toBeNull()
  })

  it('?sample= opens that sample, and switching samples updates the address', async () => {
    mockFetch(null)
    window.history.replaceState({}, '', '/?sample=left-turn#samples')
    render(<SampleViewer initial="red-light" deepLink />)
    expect(await screen.findByText('Insufficient evidence')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('radio', { name: 'Cross traffic runs a red light' }))
    expect(new URLSearchParams(window.location.search).get('sample')).toBe('red-light')
    expect(window.location.hash).toBe('#samples')
    window.history.replaceState({}, '', '/')
  })

  it('an unknown ?sample= falls back to the first sample', async () => {
    mockFetch(null)
    window.history.replaceState({}, '', '/?sample=nope')
    render(<SampleViewer deepLink />)
    expect(await screen.findByText('B · 50–100 % · Ran a red light (§ 544.007)')).toBeInTheDocument()
    window.history.replaceState({}, '', '/')
  })

  it('the speed chips appear only once there is a measured value (no "A –" before playback)', async () => {
    mockFetch(null)
    render(<SampleViewer />)
    await screen.findByText('B · 50–100 % · Ran a red light (§ 544.007)')
    expect(screen.queryByText(/^A –$/)).toBeNull()
    expect(screen.queryByText(/^B –$/)).toBeNull()
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Jump to impact' })) })
    expect(screen.getAllByText('A 31 mph').length).toBeGreaterThan(0)
  })

  it('reduced motion: nothing plays by itself', async () => {
    mockFetch(null)
    render(<SampleViewer />)
    await screen.findByText('B · 50–100 % · Ran a red light (§ 544.007)')
    expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument()
  })

  it('two viewers on one page keep their own clocks', async () => {
    mockFetch(null)
    render(<><SampleViewer /><SampleViewer initial="left-turn" /></>)
    await screen.findByText('Insufficient evidence')
    const jumps = await screen.findAllByRole('button', { name: 'Jump to impact' })
    await act(async () => { fireEvent.click(jumps[0]) })
    expect(screen.getAllByText('5.0 s')).toHaveLength(1)
    expect(screen.getAllByText('0.0 s')).toHaveLength(1)
  })
})
