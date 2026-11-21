import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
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

let stage: Status
let auto: number | null
let noAnalysis = false
let calls: { method: string; url: string; body?: string }[]

beforeEach(() => {
  window.history.replaceState({}, '', '/?case=abc123')
  stage = st('analyzing')
  auto = 4.3
  noAnalysis = false
  calls = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    calls.push({ method: init?.method ?? 'GET', url, body: init?.body as string | undefined })
    if (url.endsWith('/cases') ) return json([{ case_id: 'old1', location_type: 'parking_lot', received_at: '2026-11-21T15:02:11Z', evidence_sha256: SHA, user_vehicle: 'A', description: '', posted_limit_mph: null, weather: null, surface: null, sample: false }])
    if (url.endsWith('/status')) return json(stage)
    if (url.endsWith('/video-info')) return noAnalysis ? json({ detail: 'x' }, 404) : json(videoInfo(auto))
    if (url.endsWith('/frames-info')) return json(frames)
    if (url.endsWith('/reingest')) { stage = st('analyzing', 0); return json(stage) }
    if (url.endsWith('/impact')) { stage = st('extracting', 0); return json(stage) }
    if (url.endsWith('/cases/abc123')) return json({ case_id: 'abc123', evidence_sha256: SHA })
    return json({ detail: 'nope' }, 404)
  })
})
afterEach(() => { vi.restoreAllMocks(); vi.useRealTimers() })

describe('screen selection by status', () => {
  it('no ?case shows the upload screen and recent cases, never the demo', async () => {
    window.history.replaceState({}, '', '/')
    render(<App />)
    expect(screen.getByRole('form', { name: 'Upload dashcam video' })).toBeInTheDocument()
    expect(await screen.findByText('old1')).toBeInTheDocument()
    expect(calls.some((c) => c.url.includes('demo-left-turn'))).toBe(false)
  })

  it('analyzing shows progress with the stage name and the case hash in the header', async () => {
    render(<App />)
    expect(await screen.findByRole('progressbar', { name: 'Stage progress' })).toHaveAttribute('aria-valuenow', '50')
    expect(screen.getByText('Analyzing video…')).toBeInTheDocument()
    expect(await screen.findByText(SHA)).toBeInTheDocument()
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

  it('awaiting_calibration shows 70 frames, first/impact/last, and does not fake later stages', async () => {
    stage = st('awaiting_calibration', 100)
    render(<App />)
    expect(await screen.findByText('70 frames are ready')).toBeInTheDocument()
    expect(screen.getByAltText('Impact (frame 50)')).toHaveAttribute('src', '/api/cases/abc123/frames/50')
    expect(screen.getByAltText('Last frame (frame 69)')).toBeInTheDocument()
    expect(screen.getByText(/arrives in the next slice/)).toBeInTheDocument()
  })

  it('failed shows the message and a way out', async () => {
    stage = st('failed', 0, 'Analysis failed: bad codec')
    render(<App />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Analysis failed: bad codec')
    expect(screen.getByRole('button', { name: 'Upload another video' })).toBeInTheDocument()
  })
})

describe('failed recovery', () => {
  it('extraction failure offers "Pick the impact time again", which reopens the confirm screen and posts', async () => {
    stage = st('failed', 0, 'Frame extraction failed: boom')
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Pick the impact time again' }))
    fireEvent.click(await screen.findByRole('button', { name: /Use detected impact/ }))
    expect(await screen.findByText('Extracting frames…')).toBeInTheDocument()
    expect(calls.find((c) => c.method === 'POST')!.url).toBe('/api/cases/abc123/impact')
  })

  it('interrupted analysis (no video.json) offers "Retry analysis" which posts /reingest', async () => {
    stage = st('failed', 0, 'Processing was interrupted (server restarted?) — try again')
    noAnalysis = true
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Retry analysis' }))
    expect(await screen.findByText('Analyzing video…')).toBeInTheDocument()
    expect(calls.find((c) => c.method === 'POST')!.url).toBe('/api/cases/abc123/reingest')
  })
})

describe('impact confirmation', () => {
  it('"Use detected impact" posts the detected t, then goes back to processing', async () => {
    stage = st('awaiting_impact', 100)
    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: /Use detected impact/ }))
    expect(await screen.findByText('Extracting frames…')).toBeInTheDocument()
    expect(screen.queryByText(/frames are ready/)).not.toBeInTheDocument()
    const post = calls.find((c) => c.method === 'POST')!
    expect(post.url).toBe('/api/cases/abc123/impact')
    expect(JSON.parse(post.body!)).toEqual({ t: 4.3 })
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
