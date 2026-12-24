import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { caseIdFromUrl, rememberCase } from './lib/route'
import type { Fact, Verdict } from './types'

const DEMO_CASE = 'demo-left-turn' // results-only fixture case, opened explicitly via ?case=

// WebGL is not available in jsdom; the 3D pane is covered by lib/track tests and the build.
vi.mock('./components/ReplayCanvas', () => ({ ReplayCanvas: () => <div data-testid="replay" /> }))

const meta = {
  case_id: DEMO_CASE, evidence_sha256: 'abc123', received_at: '2026-11-21T15:02:11Z',
  location_type: 'intersection_signal', user_vehicle: 'A', sample: true,
}
const scene = {
  case_id: DEMO_CASE, evidence_sha256: 'abc123', duration_s: 7,
  road: { template: 'intersection_signal_4way' }, signals: [], vehicles: [], impact: { t: 5 },
}
const f4: Fact = {
  id: 'F4', actor: 'B', type: 'signal_state_at_entry', t: 2.1, value: { signal_state: 'green' },
  confidence: 0.8, source: 'video', evidence: {}, status: 'measured', alternative: null,
}
const verdict = (over: Partial<Verdict> = {}): Verdict => ({
  case_id: DEMO_CASE, evidence_sha256: 'abc123', status: 'ok', user_vehicle: 'A',
  split: { A: 0.09, B: 0.91 }, split_range: { A: [0.05, 0.13], B: [0.87, 0.95] }, scores: { A: 0.07, B: 0.68 },
  fired_rules: [{
    rule_id: 'left_turn_yield', title: 'Failed to yield on a left turn', statute: 'Tex. Transp. Code § 545.152',
    statute_url: 'https://example.test/545.152', charges: 'B', primary: true, weight: 0.8, confidence: 0.85,
    causation: 1, contribution: 0.68, explanation: 'B turned left.', fact_ids: ['F4'],
  }],
  facts: [f4],
  recovery: null, disputes: [], narrative: null, disclaimer: 'An evidence summary, not legal advice.', ...over,
})

let current: Verdict
beforeEach(() => {
  window.history.replaceState({}, '', `/?case=${DEMO_CASE}`)
  window.sessionStorage.clear()
  rememberCase(DEMO_CASE)
  current = verdict()
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (init?.method === 'POST') {
      current = verdict({ split: { A: 0.13, B: 0.87 }, disputes: [{
        id: 1, fact_id: 'F4', actor: 'B', old_value: { signal_state: 'green' }, new_value: { signal_state: 'green_arrow' },
        evidence_type: 'user_word', evidence_confidence: 0.3, outcome: 'contested', old_split: 0.09, new_split: 0.13,
        note: null, created_at: '2026-11-21T15:10:00Z',
      }] })
      return new Response(JSON.stringify({ dispute: current.disputes[0], verdict: current }), { status: 200 })
    }
    if (init?.method === 'DELETE') {
      current = verdict()
      return new Response(JSON.stringify(current), { status: 200 })
    }
    if (url.endsWith('/status')) return new Response(JSON.stringify({ detail: 'no pipeline status for this case' }), { status: 404 })
    if (url.endsWith('/recon') || url.includes('/render') || url.endsWith('/type-change') || url.endsWith('/vehicle-types') || url.includes('/evidence')) return new Response(JSON.stringify({ detail: 'not available' }), { status: 404 })
    const body = url.endsWith('/verdict') ? current : url.endsWith('/scene') ? scene : meta
    return new Response(JSON.stringify(body), { status: 200 })
  })
})
afterEach(() => vi.restoreAllMocks())

describe('caseIdFromUrl', () => {
  it('has no default case: no ?case= means the upload screen', () => {
    expect(caseIdFromUrl('?cached=1')).toBeNull()
    expect(caseIdFromUrl('')).toBeNull()
    expect(caseIdFromUrl('?case=')).toBeNull()
  })
  it('reads ?case=', () => expect(caseIdFromUrl('?case=abc')).toBe('abc'))
})

describe('Results screen', () => {
  it('renders header, split, rule card with statute link, facts and disclaimer', async () => {
    render(<App />)
    expect(await screen.findByText('B 91%')).toBeInTheDocument()
    expect(screen.getAllByText('abc123').length).toBeGreaterThan(0)
    const link = screen.getAllByRole('link', { name: 'Tex. Transp. Code § 545.152' })[0] // in the reason, and in every rule it checked
    expect(link).toHaveAttribute('href', 'https://example.test/545.152')
    expect(link).toHaveAttribute('target', '_blank')
    expect(screen.queryByText(/^\+[0-9.]+ to [AB]$/)).toBeNull() // no per-rule weight like '+0.68 to B' (Sid, Phase 1 review)
    expect(screen.getByText('An evidence summary, not legal advice.')).toBeInTheDocument()
  })

  it('dispute flow: open from rule card, submit, verdict updates and the log shows the dispute; reset clears it', async () => {
    render(<App />)
    await screen.findByText('B 91%')
    fireEvent.click(screen.getByRole('button', { name: 'Dispute the light on entry (driver B)' }))
    const dialog = screen.getByRole('dialog')
    fireEvent.change(within(dialog).getByLabelText('Light colour'), { target: { value: 'green_arrow' } })
    fireEvent.click(within(dialog).getByRole('button', { name: /submit dispute/i }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    const log = screen.getByRole('region', { name: 'Dispute log' })
    expect(within(log).getByText('contested')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Reset demo' }))
    await waitFor(() => expect(within(screen.getByRole('region', { name: 'Dispute log' })).getByText(/No disputes yet/)).toBeInTheDocument())
  })

  it('an insufficient-evidence verdict opens "Why no rule fired" with the reason for each rule', async () => {
    current = verdict({ status: 'insufficient_evidence', split: null, split_range: null, fired_rules: [], diagnostics: [
      { rule_id: 'unsafe_speed', title: 'Unsafe speed', driver: 'B', fired: false,
        reasons: ['missing: speed_over_limit for B was not extracted; it is produced only when a posted limit is known'] },
    ] })
    render(<App />)
    expect(await screen.findByRole('heading', { name: "Why there's no verdict" })).toBeInTheDocument()
    expect(screen.getByText("Unsafe speed (driver B): doesn't apply")).toBeInTheDocument()
    expect(screen.getByText("Speed over the limit wasn't measured for driver B: it is worked out only when a posted limit is known.")).toBeInTheDocument()
  })

  it('shows an actionable error when the API is down', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('network down'))
    render(<App />)
    expect(await screen.findByRole('alert', {}, { timeout: 5000 })).toHaveTextContent(/network down/)
  })
})
