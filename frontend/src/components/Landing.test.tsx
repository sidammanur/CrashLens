import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { resetVehicleTypesCache } from '../lib/vehicleTypes'
import { Landing } from './Landing'

const VERDICT = {
  case_id: 'demo-left-turn', evidence_sha256: 'abc', status: 'ok', user_vehicle: 'A',
  split: { A: 0.09, B: 0.91 }, split_range: { A: [0.05, 0.13], B: [0.87, 0.95] }, scores: { A: 0.07, B: 0.68 },
  fired_rules: [{
    rule_id: 'left_turn_yield', title: 'Failed to yield on a left turn', statute: 'Tex. Transp. Code § 545.152',
    statute_url: 'https://example.test', charges: 'B', primary: true, weight: 0.8, confidence: 0.85, causation: 1,
    contribution: 0.68, explanation: '', fact_ids: [],
  }],
  facts: [], recovery: null, disputes: [], narrative: null, disclaimer: '',
}

const serve = (sample: boolean) =>
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url) => {
    const u = String(url)
    if (u.endsWith('/cases/demo-left-turn/verdict'))
      return sample ? new Response(JSON.stringify(VERDICT), { status: 200 }) : new Response('{"detail":"no"}', { status: 404 })
    if (u.endsWith('/cases'))
      return new Response(JSON.stringify(sample ? [{ case_id: 'demo-left-turn', evidence_sha256: 'abc', received_at: '2026-11-21T15:02:11Z', location_type: 'intersection_signal', user_vehicle: 'A', sample: true }] : []), { status: 200 })
    return new Response('[]', { status: 200 })
  })

beforeEach(() => resetVehicleTypesCache())
afterEach(() => vi.restoreAllMocks())

describe('Landing', () => {
  it('leads with what CrashLens does and its two actions', async () => {
    serve(true)
    render(<Landing onUploaded={() => {}} onOpen={() => {}} />)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(/dashcam footage/i)
    expect(screen.getByRole('link', { name: 'Analyze a dashcam video' })).toHaveAttribute('href', '#upload')
    const sample = await screen.findByRole('link', { name: 'Explore a sample case' })
    expect(sample).toHaveAttribute('href', '?case=demo-left-turn')
  })

  it("shows the sample case's real verdict, read from the case, not typed into the page", async () => {
    serve(true)
    render(<Landing onUploaded={() => {}} onOpen={() => {}} />)
    const card = await screen.findByRole('figure', { name: /sample case/i })
    expect(within(card).getByText('Failed to yield on a left turn')).toBeInTheDocument()
    expect(within(card).getByText('A 9%')).toBeInTheDocument()
    expect(within(card).getByText('B 91%')).toBeInTheDocument()
  })

  it('offers no sample case when none is installed, and never requests it', async () => {
    const fetch = serve(false)
    render(<Landing onUploaded={() => {}} onOpen={() => {}} />)
    await screen.findByRole('heading', { name: 'Analyze a video' })
    await new Promise((r) => setTimeout(r, 0))
    expect(screen.queryByRole('link', { name: 'Explore a sample case' })).toBeNull()
    expect(screen.queryByRole('figure', { name: /sample case/i })).toBeNull()
    expect(fetch.mock.calls.some(([u]) => String(u).includes('demo-left-turn'))).toBe(false)
  })

  it('explains the three steps and puts the upload form in numbered steps', () => {
    serve(false)
    render(<Landing onUploaded={() => {}} onOpen={() => {}} />)
    const how = screen.getByRole('list', { name: 'How it works, in three steps' })
    expect(within(how).getAllByRole('listitem')).toHaveLength(3)
    const form = screen.getByRole('form', { name: 'Upload dashcam video' })
    const steps = within(form).getAllByRole('group').map((g) => g.getAttribute('aria-label'))
    expect(steps).toEqual(['Step 1 of 3: Your video', 'Step 2 of 3: The crash', 'Step 3 of 3: The camera car'])
  })

  it('moves focus to the upload form from the main action', () => {
    serve(false)
    render(<Landing onUploaded={() => {}} onOpen={() => {}} />)
    fireEvent.click(screen.getByRole('link', { name: 'Analyze a dashcam video' }))
    expect(document.activeElement).toBe(screen.getByRole('heading', { name: 'Analyze a video' }))
  })
})
