import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { rememberCase } from './lib/route'
import type { Stage, Status, VideoInfo } from './types'

vi.mock('./components/ReplayCanvas', () => ({ ReplayCanvas: () => <div data-testid="replay" /> }))

const SHA = 'f'.repeat(64)
const st = (stage: Stage, percent = 50, message = 'working'): Status => ({ stage, percent, message, updated_at: 'x' })
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

const videoInfo = (auto: number | null): VideoInfo => ({
  evidence_sha256: SHA, fps: 30, frame_count: 240, duration_s: 8, width: 320, height: 240, thumb_fps: 2,
  thumbs: Array.from({ length: 16 }, (_, i) => `${String(i).padStart(4, '0')}.jpg`),
  impact: { evidence_sha256: SHA, auto_t: auto, signals: { visual: { t: auto, score: 20, threshold: 8 }, audio: null }, confirmed_t: null },
})
const frames = {
  evidence_sha256: SHA, fps: 10, clip_start_s: 0, impact_t_clip: 5, source_fps: 30,
  frames: Array.from({ length: 70 }, (_, i) => ({ i, t: i / 10, src_t: i / 10, file: `${String(i).padStart(3, '0')}.jpg` })),
}

const detections = {
  evidence_sha256: SHA, fps: 10, width: 640, height: 360, model: 'test',
  frames: Array.from({ length: 70 }, (_, i) => ({
    i, t: i / 10, objects: i === 0 ? [{ track: 7, cls: 'car', bbox: [100, 80, 140, 100], conf: 0.9, state: null }] : [],
  })),
  tracks: [{ track: 7, cls: 'car', first: 0, last: 30, n: 31, mean_conf: 0.9 }],
}

let stage: Status
let auto: number | null
let longInfo: VideoInfo | null = null
let noAnalysis = false
let hasDetections = true
let calls: { method: string; url: string; body?: string }[]
let layout: unknown = null
let candidates: unknown = null
let calCheck: unknown = null

beforeEach(() => {
  window.history.replaceState({}, '', '/?case=abc123')
  window.sessionStorage.clear()
  rememberCase('abc123')
  stage = st('analyzing')
  auto = 4.3
  longInfo = null
  noAnalysis = false
  hasDetections = true
  calls = []
  layout = null
  candidates = null
  calCheck = null
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    calls.push({ method: init?.method ?? 'GET', url, body: init?.body as string | undefined })
    if (url.endsWith('/cases') ) return json([{ case_id: 'old1', location_type: 'parking_lot', received_at: '2026-11-21T15:02:11Z', evidence_sha256: SHA, user_vehicle: 'A', description: '', posted_limit_mph: null, weather: null, surface: null, sample: false }])
    if (url.endsWith('/status')) return json(stage)
    if (url.endsWith('/video-info')) return noAnalysis ? json({ detail: 'x' }, 404) : json(longInfo ?? videoInfo(auto))
    if (url.endsWith('/frames-info')) return json(frames)
    if (url.endsWith('/layout')) return layout ? json(layout) : json({ detail: 'x' }, 404)
    if (url.endsWith('/candidates')) return candidates ? json(candidates) : json({ detail: 'x' }, 404)
    if (url.endsWith('/calibration/check')) return json(calCheck ?? { corners: [], problems: [] })
    if (url.endsWith('/reingest')) { stage = st('analyzing', 0); return json(stage) }
    if (url.endsWith('/impact')) { stage = st('extracting', 0); return json(stage) }
    if (url.endsWith('/detections')) return hasDetections ? json(detections) : json({ detail: 'x' }, 404)
    if (url.endsWith('/calibration') && init?.method === 'POST') { stage = st('reconstructing', 0, 'Measuring the road'); return json(stage) }
    if (url.endsWith('/calibration')) return json({ detail: 'none' }, 404)
    if (url.endsWith('/evidence')) return json({ crash_time: null, items: [] })
    if (url.endsWith('/cases/abc123')) return json({ case_id: 'abc123', evidence_sha256: SHA })
    return json({ detail: 'nope' }, 404)
  })
})
afterEach(() => { vi.restoreAllMocks(); vi.useRealTimers() })

describe('opening the site', () => {
  it('a fresh visit shows the landing (never an old case) even if the address still names one', async () => {
    window.sessionStorage.clear() // a new tab: this visit hasn't opened any case
    window.history.replaceState({}, '', '/?case=abc123')
    render(<App />)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Dashcam footage, quantified')
    expect(screen.getAllByRole('link', { name: /Analyze a video/ })[0]).toHaveAttribute('href', '?page=analyze')
    expect(window.location.search).toBe('')
    expect(calls.some((c) => c.url.includes('/cases/abc123'))).toBe(false)
  })
})

describe('screen selection by status', () => {
  it('?page=analyze shows the upload screen and this browser’s earlier cases, never the demo', async () => {
    window.localStorage.setItem('crashlens.myCases', JSON.stringify(['old1'])) // uploaded from this browser
    window.history.replaceState({}, '', '/?page=analyze')
    render(<App />)
    expect(await screen.findByRole('form', { name: 'Upload dashcam video' })).toBeInTheDocument() // the screen loads on demand
    expect(await screen.findByText('old1')).toBeInTheDocument()
    expect(calls.some((c) => c.url.includes('demo-left-turn'))).toBe(false)
  })

  it('queued says the case is waiting its turn and how many are ahead', async () => {
    stage = st('queued', 0, 'Waiting for 1 earlier case to finish')
    render(<App />)
    expect(await screen.findByText(/Waiting for the case ahead to finish/)).toBeInTheDocument()
    expect(screen.getByText(/Waiting for 1 earlier case to finish/)).toBeInTheDocument()
  })

  it('analyzing shows progress with the stage name', async () => {
    render(<App />)
    expect(await screen.findByRole('progressbar', { name: 'Stage progress' })).toHaveAttribute('aria-valuenow', '50')
    expect(screen.getByText('Reading the video…')).toBeInTheDocument()
    expect(screen.queryByText(SHA)).toBeNull() // the hash is in Technical details and the export, not every screen's header
  })

  it('awaiting_impact shows the video, scrub strip and the detected impact', async () => {
    stage = st('awaiting_impact', 100)
    render(<App />)
    expect(await screen.findByRole('button', { name: /Use detected impact \(t = 4\.3 s\)/ })).toBeInTheDocument()
    expect(document.querySelector('video')).toHaveAttribute('src', '/api/cases/abc123/video')
    expect(screen.getAllByRole('button', { name: /Jump to \d/ })).toHaveLength(16)
    expect(screen.getByTestId('auto-marker')).toBeInTheDocument()
  })

  it('null auto_t says so and requires a manual pick', async () => {
    stage = st('awaiting_impact', 100)
    auto = null
    render(<App />)
    expect(await screen.findByText(/No clear impact was detected/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Use detected impact/ })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Set impact to current time/ })).toBeInTheDocument()
  })

  it('awaiting_calibration shows the 4-point tool with detected boxes and posts the calibration', async () => {
    stage = st('awaiting_calibration', 100)
    render(<App />)
    expect(await screen.findByRole('heading', { name: /Mark your lane/ })).toBeInTheDocument()
    expect(screen.getAllByRole('slider', { name: /corner/ })).toHaveLength(4)
    const nl = screen.getByRole('slider', { name: 'near-left corner' })
    const before = nl.getAttribute('aria-valuetext')
    fireEvent.keyDown(nl, { key: 'ArrowRight', shiftKey: true })
    expect(nl.getAttribute('aria-valuetext')).not.toBe(before)
    fireEvent.change(screen.getByLabelText('Lane width'), { target: { value: '3.35' } })
    fireEvent.click(screen.getByLabelText(/the center line: traffic beyond it comes the other way/))
    fireEvent.click(screen.getByRole('button', { name: 'Next: the other vehicle' })) // step 2 of 2: the other vehicle
    // the detector's box on frame 0 can be tapped as the other vehicle
    fireEvent.click(screen.getByRole('button', { name: /Vehicle 1 \(car\)/ }))
    expect(screen.getByText('Tapped on frame 0.')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Reconstruct the crash' }))
    // the optional evidence step comes next, while the analysis runs; skipping it shows the progress
    expect(await screen.findByRole('heading', { name: 'Add evidence before the verdict' })).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Measuring the road')
    fireEvent.click(screen.getByRole('button', { name: 'Skip this step' }))
    expect(await screen.findByText('Measuring the road…')).toBeInTheDocument()
    const post = calls.find((c) => c.method === 'POST' && c.url.endsWith('/calibration'))!
    const body = JSON.parse(post.body!)
    expect(body.points).toHaveLength(4)
    expect(body.width_m).toBe(3.35)
    expect(body.length_m).toBe(12.19)
    expect(body.other).toEqual({ frame: 0, u: 120, v: 90 })
    expect(body.left_line).toBe('centre')
  })

  it('says which calibration corner did not snap to the paint, and why', async () => {
    stage = st('awaiting_calibration', 100)
    calCheck = { problems: [], corners: [
      { corner: 'near-left', snapped: true, reason: null, contrast: 60, at: [0, 0] },
      { corner: 'near-right', snapped: true, reason: null, contrast: 60, at: [0, 0] },
      { corner: 'far-right', snapped: true, reason: null, contrast: 60, at: [0, 0] },
      { corner: 'far-left', snapped: false, reason: 'no lane paint within 8 px of the click (contrast 11, needs 25)', contrast: 11, at: [0, 0] },
    ] }
    render(<App />)
    const row = await screen.findByRole('listitem', { name: /Corner 4 \(far-left\)/ })
    await waitFor(() => expect(row).toHaveTextContent(/Not on the paint: no lane paint within 8 px of the click/))
    expect(screen.getByRole('listitem', { name: /Corner 1 \(near-left\)/ })).toHaveTextContent('On the paint')
  })

  it('"Keep my click" confirms a corner that did not snap and sends it with the calibration', async () => {
    stage = st('awaiting_calibration', 100)
    calCheck = { problems: [], corners: [
      { corner: 'near-left', snapped: false, reason: 'no lane paint within 11 px of the click (contrast 9, needs 12)', contrast: 9, at: [0, 0] },
      { corner: 'near-right', snapped: true, reason: null, contrast: 60, at: [0, 0] },
      { corner: 'far-right', snapped: true, reason: null, contrast: 60, at: [0, 0] },
      { corner: 'far-left', snapped: true, reason: null, contrast: 60, at: [0, 0] },
    ] }
    render(<App />)
    const row = await screen.findByRole('listitem', { name: /Corner 1 \(near-left\)/ })
    fireEvent.click(await screen.findByRole('button', { name: 'Keep my click for corner 1' }))
    expect(row).toHaveTextContent(/Kept your click/)
    expect(screen.getByText(/counts half as much as a corner on the paint/)).toBeInTheDocument()
    expect(screen.getByRole('slider', { name: /near-left corner/ })).toHaveAttribute('data-status', 'kept')
    fireEvent.click(screen.getByRole('button', { name: 'Next: the other vehicle' })) // step 2 of 2: the other vehicle
    fireEvent.click(screen.getByRole('button', { name: /Vehicle 1 \(car\)/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Reconstruct the crash' }))
    await waitFor(() => expect(calls.some((x) => x.method === 'POST' && x.url.endsWith('/calibration'))).toBe(true))
    const body = JSON.parse(calls.find((x) => x.method === 'POST' && x.url.endsWith('/calibration'))!.body!)
    expect(body.confirmed).toEqual([true, false, false, false])
  })

  it('the calibration panel is grouped, and the steps stay on screen', async () => {
    stage = st('awaiting_calibration', 100)
    render(<App />)
    await screen.findByRole('heading', { name: /Mark your lane/ })
    for (const name of ['Lane lines', 'Road setup']) expect(screen.getByRole('group', { name })).toBeInTheDocument()
    expect(screen.queryByRole('group', { name: 'Other vehicle (B)' })).toBeNull() // the lane first, then the vehicle
    const steps = screen.getByRole('navigation', { name: 'Steps' })
    expect(steps).toHaveTextContent(/Video.*About the crash.*Impact.*Calibrate.*Other vehicle.*Results & evidence/)
    const lit = (name: string) => within(steps).getByText(name).closest('[aria-current="step"]') !== null
    expect([lit('Calibrate'), lit('Other vehicle')]).toEqual([true, false]) // only the current step is lit
    fireEvent.click(screen.getByRole('button', { name: 'Next: the other vehicle' })) // step 2 of 2: the other vehicle
    expect(screen.getByRole('group', { name: 'Other vehicle (B)' })).toBeInTheDocument()
    expect([lit('Calibrate'), lit('Other vehicle')]).toEqual([false, true])
  })

  it('with several plausible other vehicles, a tap is required and the suggestions are listed', async () => {
    stage = st('awaiting_calibration', 100)
    const c = (track: number) => ({ track, cls: 'car', plausible: true, score: 3, closing_per_s: 1, time_to_contact_s: 1.2,
                                     nearness: 0.8, converging_per_s: 0, last_frame: 0, bbox: [100, 80, 140, 100] })
    candidates = { impact_frame: 50, candidates: [c(7), c(9)], plausible: [7, 9], tap_required: true }
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Next: the other vehicle' }))
    expect(await screen.findByText(/Tap the other vehicle: 2 could be it/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Reconstruct the crash' })).toBeDisabled()
    expect(screen.getByRole('button', { name: /Show suggestion 1 \(car/ })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Vehicle 1 \(car\)/ }))
    expect(screen.getByRole('button', { name: 'Reconstruct the crash' })).toBeEnabled()
  })

  it('with exactly one plausible other vehicle, it is pre-selected for confirmation', async () => {
    stage = st('awaiting_calibration', 100)
    candidates = { impact_frame: 50, plausible: [7], tap_required: false, candidates: [{ track: 7, cls: 'car', plausible: true, score: 3,
                   closing_per_s: 1, time_to_contact_s: 1.2, nearness: 0.8, converging_per_s: 0, last_frame: 0, bbox: [100, 80, 140, 100] }] }
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Next: the other vehicle' }))
    expect(await screen.findByText(/Suggested: the only vehicle approaching yours/)).toBeInTheDocument()
    expect(screen.getByTestId('calibration-instruction')).not.toHaveTextContent('Ready') // not until it is confirmed
    fireEvent.click(screen.getByRole('button', { name: 'Yes, this is the other vehicle' }))
    expect(screen.getByTestId('calibration-instruction')).toHaveTextContent('Ready')
    fireEvent.click(screen.getByRole('button', { name: 'Reconstruct the crash' }))
    await waitFor(() => expect(calls.some((x) => x.method === 'POST' && x.url.endsWith('/calibration'))).toBe(true))
    const body = JSON.parse(calls.find((x) => x.method === 'POST' && x.url.endsWith('/calibration'))!.body!)
    expect(body.other).toEqual({ frame: 0, u: 120, v: 90 })
  })

  it('a failed reconstruction offers "Adjust the calibration", which reopens the tool', async () => {
    stage = st('failed', 0, 'Reconstruction failed: no other vehicle')
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Adjust the calibration' }))
    expect(await screen.findByRole('heading', { name: /Mark your lane/ })).toBeInTheDocument()
  })

  it('failed shows the message and a way out', async () => {
    stage = st('failed', 0, 'Analysis failed: bad codec')
    render(<App />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Analysis failed: bad codec')
    expect(screen.getByRole('button', { name: 'Upload another video' })).toBeInTheDocument()
  })
})

describe('long recordings', () => {
  it('plays the cropped excerpt, lists the possible crash moments and formats minutes', async () => {
    stage = st('awaiting_impact', 100)
    longInfo = {
      evidence_sha256: SHA, fps: 30, frame_count: 9000, duration_s: 300, width: 1280, height: 720, thumb_fps: 0.8,
      thumbs: Array.from({ length: 240 }, (_, i) => `${String(i).padStart(4, '0')}.jpg`),
      impact: {
        evidence_sha256: SHA, auto_t: 134.2, confirmed_t: null,
        signals: { visual: { t: 134.2, score: 20, threshold: 6 }, audio: null },
        candidates: [{ t: 134.2, score: 20 }, { t: 61.5, score: 7 }],
        crop: { start_s: 124.2, end_s: 139.2, around_t: 134.2 },
      },
    }
    render(<App />)
    expect(await screen.findByText(/cropped it to 2:04\.2–2:19\.2 around the strongest jolt \(2:14\.2\)/)).toBeInTheDocument()
    expect(document.querySelector('video')).toHaveAttribute('src', '/api/cases/abc123/crop.mp4')
    expect(screen.getByRole('button', { name: '2:14.2 · strongest' })).toBeInTheDocument()
    // the strip shows only the neighbourhood of the crash, not all 240 thumbnails
    expect(screen.getAllByRole('button', { name: /Jump to \d/ }).length).toBeLessThan(40)
    // picking a moment outside the excerpt switches to the full recording
    fireEvent.click(screen.getByRole('button', { name: '1:01.5' }))
    expect(document.querySelector('video')).toHaveAttribute('src', '/api/cases/abc123/video')
    fireEvent.click(screen.getByRole('button', { name: /Use detected impact \(t = 2:14\.2\)/ }))
    expect(await screen.findByText('Preparing the frames around the crash…')).toBeInTheDocument()
    expect(JSON.parse(calls.find((c) => c.method === 'POST')!.body!)).toEqual({ t: 134.2 })
  })
})

describe('failed recovery', () => {
  it('extraction failure offers "Pick the impact time again", which reopens the confirm screen and posts', async () => {
    stage = st('failed', 0, 'Frame extraction failed: boom')
    hasDetections = false
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Pick the impact time again' }))
    fireEvent.click(await screen.findByRole('button', { name: /Use detected impact/ }))
    expect(await screen.findByText('Preparing the frames around the crash…')).toBeInTheDocument()
    expect(calls.find((c) => c.method === 'POST')!.url).toBe('/api/cases/abc123/impact')
  })

  it('interrupted analysis (no video.json) offers "Retry analysis" which posts /reingest', async () => {
    stage = st('failed', 0, 'Processing was interrupted (the server may have restarted). Try again.')
    noAnalysis = true
    hasDetections = false
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Retry analysis' }))
    expect(await screen.findByText('Reading the video…')).toBeInTheDocument()
    expect(calls.find((c) => c.method === 'POST')!.url).toBe('/api/cases/abc123/reingest')
  })
})

describe('impact confirmation', () => {
  it('"Use detected impact" posts the detected t, then goes back to processing', async () => {
    stage = st('awaiting_impact', 100)
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: /Use detected impact/ }))
    expect(await screen.findByText('Preparing the frames around the crash…')).toBeInTheDocument()
    expect(screen.queryByText(/frames are ready/)).not.toBeInTheDocument()
    const post = calls.find((c) => c.method === 'POST')!
    expect(post.url).toBe('/api/cases/abc123/impact')
    expect(JSON.parse(post.body!)).toEqual({ t: 4.3 })
  })

  it('a broadcast composite asks for the road camera view and posts the crop with the impact', async () => {
    stage = st('awaiting_impact', 100)
    layout = { evidence_sha256: SHA, kind: 'multi_view', reason: '2 sharp panel(s) and 2 blurred fill band(s) detected',
               panels: [], suggested_crop: { x: 80, y: 120, w: 160, h: 120 } }
    render(<App />)
    expect(await screen.findByRole('heading', { name: /edited or broadcast video/ })).toBeInTheDocument()
    expect(screen.getByLabelText('Road view x')).toHaveValue(80)
    fireEvent.change(screen.getByLabelText('Road view y'), { target: { value: '110' } })
    fireEvent.click(screen.getByRole('button', { name: /Use detected impact/ }))
    await waitFor(() => expect(calls.some((c) => c.method === 'POST')).toBe(true))
    expect(JSON.parse(calls.find((c) => c.method === 'POST')!.body!)).toEqual({ t: 4.3, road_view: { x: 80, y: 110, w: 160, h: 120 } })
  })

  it('"Set impact to current time" posts the video currentTime', async () => {
    stage = st('awaiting_impact', 100)
    render(<App />)
    const btn = await screen.findByRole('button', { name: /Set impact to current time/ })
    const video = document.querySelector('video')!
    Object.defineProperty(video, 'currentTime', { value: 2.5, writable: true })
    fireEvent.click(btn)
    await waitFor(() => expect(calls.some((c) => c.method === 'POST')).toBe(true))
    expect(JSON.parse(calls.find((c) => c.method === 'POST')!.body!)).toEqual({ t: 2.5 })
  })

  it('clicking a thumbnail seeks the video', async () => {
    stage = st('awaiting_impact', 100)
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Jump to 3.5 s' }))
    expect(document.querySelector('video')!.currentTime).toBe(3.5)
    expect(screen.getByRole('button', { name: /Set impact to current time \(3\.5 s\)/ })).toBeInTheDocument()
  })
})

describe('status polling lifecycle', () => {
  const statusCalls = () => calls.filter((c) => c.url.endsWith('/status')).length

  it('polls every second until a resting stage, then stops', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    render(<App />)
    await waitFor(() => expect(statusCalls()).toBe(1))
    await act(() => vi.advanceTimersByTimeAsync(1000))
    expect(statusCalls()).toBe(2)
    stage = st('awaiting_impact', 100)
    await act(() => vi.advanceTimersByTimeAsync(1000))
    expect(statusCalls()).toBe(3)
    await act(() => vi.advanceTimersByTimeAsync(5000))
    expect(statusCalls()).toBe(3)
  })

  it('stops polling on unmount', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const { unmount } = render(<App />)
    await waitFor(() => expect(statusCalls()).toBe(1))
    unmount()
    await act(() => vi.advanceTimersByTimeAsync(5000))
    expect(statusCalls()).toBe(1)
  })
})
