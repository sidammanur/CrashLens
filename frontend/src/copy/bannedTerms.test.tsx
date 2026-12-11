/**
 * User-facing text uses plain language: none of the banned terms in banned-terms.json (tool names, fact IDs,
 * snake_case field names) may appear outside the Technical details section and the Credits / How it works pages.
 * Two checks: the rendered text of the screens fed realistic data (including real rules-engine reasons and
 * reconstruction warnings), and a static scan of the strings in the components' source.
 */
import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App'
import { FailedPanel } from '../components/FailedPanel'
import { ProcessingScreen } from '../components/ProcessingScreen'
import { rememberCase } from '../lib/route'
import type { Status } from '../types'
import cfg from './banned-terms.json'

vi.mock('../components/ReplayCanvas', () => ({ ReplayCanvas: () => <div data-testid="replay" /> }))
vi.mock('../components/SourceVideo', () => ({ SourceVideo: () => <div data-testid="video" /> }))

const ALLOWED_FILES = ['TechnicalDetails.tsx', 'pages/CreditsPage.tsx', 'pages/HowItWorksPage.tsx']

const termRx = (t: string) => new RegExp(`(?<![A-Za-z])${t.replace(/ /g, '\\s+')}(?![A-Za-z])`, 'i')

function bannedIn(text: string): string[] {
  const hits = cfg.terms.filter((t) => termRx(t).test(text))
  for (const [name, rx] of Object.entries(cfg.patterns)) {
    const m = text.match(new RegExp(rx))
    if (m) hits.push(`${name} "${m[0]}"`)
  }
  return hits
}

/** Visible text and accessible labels outside the Technical details section. */
function visibleText(): string {
  const clone = document.body.cloneNode(true) as HTMLElement
  clone.querySelectorAll('[data-technical-details], script, style').forEach((n) => n.remove())
  const labels = [...clone.querySelectorAll('[aria-label]')].map((n) => n.getAttribute('aria-label')).join('\n')
  return `${clone.textContent ?? ''}\n${labels}`
}

const CASE = 'case-1'
const fact = (id: string, actor: 'A' | 'B', type: string, value: Record<string, unknown>) => ({
  id, actor, type, t: 4, value, confidence: 0.8, source: 'video', status: 'measured', alternative: null,
  evidence: { window_s: [4.3, 4.7], samples: { measured: 4, interpolated: 8 }, method: 'Kalman RTS speed over the window' },
})
const verdict = {
  case_id: CASE, evidence_sha256: 'abc', status: 'ok', user_vehicle: 'A',
  split: { A: 0.09, B: 0.91 }, split_range: { A: [0.05, 0.5], B: [0.5, 0.95] }, scores: { A: 0.07, B: 0.68 },
  confidence_level: 'low',
  confidence_reasons: [
    'oncoming_ttc_s for B: ttc_s = 2.60 with sigma 0.40; at -1 sigma no primary rule holds',
    'the evidence for a primary violation is weak (0.30; a confident split needs 0.50)',
  ],
  fired_rules: [{
    rule_id: 'left_turn_yield', title: 'Failed to yield on a left turn', statute: 'Tex. Transp. Code § 545.152',
    statute_url: 'https://example.test', charges: 'B', primary: true, weight: 0.8, confidence: 0.85, causation: 1,
    contribution: 0.68, explanation: 'B turned left while A was 2.6 s away.', fact_ids: ['F2', 'F3'],
    basis: 'evidence', basis_note: 'speed_over_limit based on a photo (evidence E1)',
  }],
  facts: [
    fact('F1', 'A', 'speed_over_limit', { speed_mph: 41, limit_mph: 35, over_mph: 6 }),
    fact('F2', 'B', 'turning_left', { heading_change_deg: 74 }),
    fact('F3', 'B', 'oncoming_ttc_s', { ttc_s: 2.6, other: 'A', distance_m: 30 }),
    fact('F7', 'B', 'could_avoid', { could_avoid: true, stop_distance_m: 20.1, gap_m: 25 }),
    fact('F4', 'A', 'could_avoid', { could_avoid: false, stop_distance_m: 248.3, gap_m: 28.9, speed_mph: 109.6,
      stop_distance_range_m: { 0: 248.3, 1: 277.4 }, vehicle_type: 'compact_sedan', within_braking_uncertainty: false }),
    fact('F5', 'A', 'impact', { impact_type: 'head_on', contact: { A: 'front', B: 'front' }, closing_speed_ms: 67.46 }),
    fact('F6', 'B', 'signal_state_at_entry', { signal_state: 'green_arrow', crossed_stop_line: true }),
  ],
  diagnostics: [
    { rule_id: 'red_light', title: 'Ran a red light', driver: 'A', fired: false,
      reasons: ['false: signal_state_at_entry.signal_state = green for A (needs eq red), confidence 0.53'] },
    { rule_id: 'stop_sign', title: 'Failed to stop at a stop sign', driver: 'A', fired: false,
      reasons: ['missing: stopped_at_stop_sign for A was not extracted; it is produced only at a stop-sign intersection (reconstruction of the approach)'] },
    { rule_id: 'following', title: 'Followed too closely', driver: 'A', fired: false,
      reasons: ['none of the alternatives held:', 'missing: following_time_gap for A was not extracted; it is produced when one vehicle followed the other in the same lane before a rear-end impact (reconstruction)', 'false: could_avoid.could_avoid = False for A (needs eq True), confidence 0.41'] },
    { rule_id: 'left_turn_yield', title: 'Failed to yield on a left turn', driver: 'B', fired: true,
      reasons: ['held: turning_left. = present (eq present), confidence 0.92', 'held: oncoming_ttc_s.ttc_s = 2.6 (lt 4.0), confidence 0.85'] },
  ],
  conflicts: [{ fact_type: 'contact_point', driver: 'A', evidence_id: 'E1', source: 'photo', evidence_value: 'rear_left',
    video_value: 'front', video_fact: 'F5', rule_id: 'left_turn_yield', hint: 'check the impact_type' }],
  corroborations: [{ fact_type: 'signal_state_at_entry', driver: 'B', evidence_id: 'E2', source: 'witness' }],
  video_only: { status: 'ok', split: { A: 0.2, B: 0.8 }, confidence_level: 'normal' },
  recovery: null,
  disputes: [{ id: 1, fact_id: 'F6', actor: 'B', old_value: { signal_state: 'green' }, new_value: { signal_state: 'green_arrow' },
    evidence_type: 'user_word', evidence_confidence: 0.3, outcome: 'contested', old_split: 0.09, new_split: 0.13, note: null,
    created_at: '2026-11-21T15:10:00Z' }],
  narrative: null, disclaimer: 'An evidence summary, not legal advice.',
}
const recon = {
  evidence_sha256: 'abc', other_track: 5, other_cls: 'car', focal_px: 448, focal_source: 'assumed', camera_height_m: 3.64,
  ego_frames_ok: 49, ego_frames_total: 69, other_frames: 18, signal_source: 'detected', signals_inferred: ['sig-B'],
  confidence: 0.48, corners_snapped: 0,
  corners: [{ corner: 'near-left', snapped: false, reason: 'no lane paint within 8 px of the click (contrast 0, needs 25)' }],
  warnings: [
    "The lens angle couldn't be measured from the lane you marked, so a typical 110° dashcam lens was assumed. Distances along the road may be off; marking a longer stretch of lane helps.",
    '4 of the 4 corners you placed are not on a painted lane line. If your lane has painted lines, move those corners onto them.',
  ],
  overlay_check: null,
}
const meta = { case_id: CASE, evidence_sha256: 'abc', received_at: '2026-11-21T15:02:11Z', location_type: 'intersection_signal',
  user_vehicle: 'A', sample: false, description: '', posted_limit_mph: 35, weather: null, surface: null }
const scene = { case_id: CASE, evidence_sha256: 'abc', fps: 10, duration_s: 7, clip_offset_s: 0,
  road: { template: 'intersection_signal_4way' }, signals: [],
  vehicles: ['A', 'B'].map((id) => ({ id, type: 'compact_sedan', size: [4.5, 1.8], color: '#fff',
    track: [{ t: 4.7, x: 0, y: 0, heading: 0, speed: 10, sigma: 0.3, kind: 'interpolated' }] })),
  impact: { t: 5, type: 'head_on', point: [0, 0], contact: {} } }

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

describe('plain language on every screen', () => {
  beforeEach(() => {
    window.sessionStorage.clear()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/status')) return json({ stage: 'done', percent: 100, message: '6 facts measured', evidence_sha256: 'abc' })
      if (url.endsWith('/verdict')) return json(verdict)
      if (url.endsWith('/scene')) return json(scene)
      if (url.endsWith('/recon')) return json(recon)
      if (url.endsWith('/vehicle-types')) return json([])
      if (url.endsWith('/evidence')) return json({ items: [], crash_time: null })
      if (url.endsWith(`/cases/${CASE}`)) return json(meta)
      return json({ detail: 'not available' }, 404)
    })
  })
  afterEach(() => vi.restoreAllMocks())

  it('results screen', async () => {
    window.history.replaceState({}, '', `/?case=${CASE}`)
    rememberCase(CASE)
    render(<App />)
    await screen.findByRole('region', { name: 'Facts' })
    await waitFor(() => expect(screen.getByText(/How reliable the rebuilt scene is/)).toBeInTheDocument())
    expect(document.querySelector('[data-technical-details]')).not.toBeNull()
    const text = visibleText()
    expect(text).toContain('Driver A was going 41 mph where the limit is 35 mph')
    expect(text).toContain("Driver A's light on entry was green; this rule needs red.")
    expect(text).toContain('within its own margin of error')
    expect(document.querySelector('[data-technical-details]')?.textContent).toMatch(/F1.*speed_over_limit/)
    expect(text).not.toMatch(/\bundefined\b|\bNaN\b|\[object /)
    expect(bannedIn(text)).toEqual([])
  })

  it('processing stages, with the backend messages of each step', () => {
    const steps: [Status['stage'], string][] = [
      ['analyzing', 'Finding the moment of impact'], ['extracting', 'Preparing the frames around the crash'],
      ['detecting', 'Getting ready to find vehicles'],
      ['detecting', 'Finding vehicles and traffic lights and following each one (frame 6 of 70)'],
      ['reconstructing', 'Measuring the road'], ['reconstructing', "Working out speeds and positions: your car's motion (frame 12 of 69)"],
      ['reconstructing', 'Working out speeds and positions: the other vehicle'], ['reconstructing', 'Rebuilding the scene'],
      ['judging', 'Checking traffic laws'],
    ]
    for (const [stage, message] of steps) {
      const { unmount } = render(<ProcessingScreen status={{ stage, percent: 40, message, evidence_sha256: 'abc', updated_at: '' } as Status} />)
      expect(bannedIn(visibleText())).toEqual([])
      unmount()
    }
    render(<ProcessingScreen status={{ stage: 'reconstructing', percent: 5, message: 'Measuring the road', evidence_sha256: 'abc', updated_at: '' } as Status} />)
    expect(screen.getByRole('status')).toHaveTextContent('Measuring the road')
  })

  it('a refusal', () => {
    render(<FailedPanel message="Rebuilding the scene failed: The other vehicle wasn't seen clearly on the road in enough frames (at least 3). Tap it on a frame where it is fully in view."
                        onHome={() => undefined} retry="calibrate" onRetry={() => undefined} />)
    expect(bannedIn(visibleText())).toEqual([])
  })

  it('the banned list itself catches what it should', () => {
    expect(bannedIn('Detecting vehicles (YOLO11 + ByteTrack)')).toEqual(['YOLO', 'ByteTrack'])
    expect(bannedIn('F4 · left_of_center')).toEqual(['fact id "F4"', 'snake_case field name "left_of_center"'])
    expect(bannedIn('optical  flow and Core ML')).toEqual(['optical flow', 'Core ML'])
  })
})

describe('component source strings', () => {
  const sources = import.meta.glob('../components/**/*.tsx', { query: '?raw', import: 'default', eager: true }) as Record<string, string>

  it('has no tool names in any string or text outside the allowed files', () => {
    const bad: string[] = []
    const files = Object.entries(sources).filter(([p]) => !p.includes('.test.'))
    expect(files.length).toBeGreaterThan(30)
    for (const [path, raw] of files) {
      const rel = path.replace('../components/', '')
      if (ALLOWED_FILES.includes(rel)) continue
      const src = raw.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:])\/\/.*$/gm, '$1')
      const strings = [...src.matchAll(/'([^'\n]*)'|"([^"\n]*)"|`([^`]*)`|>([^<>{}]+)</g)].map((m) => m[1] ?? m[2] ?? m[3] ?? m[4])
      for (const s of strings) {
        const hits = cfg.terms.filter((t) => termRx(t).test(s))
        if (hits.length) bad.push(`${rel}: "${s.trim().slice(0, 80)}" -> ${hits.join(', ')}`)
      }
    }
    expect(bad).toEqual([])
  })
})
