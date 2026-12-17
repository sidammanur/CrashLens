import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { EvidenceItem, Verdict } from '../../types'
import { RuleCard } from '../RuleCard'
import { CarDiagram } from './CarDiagram'
import { EvidenceNotes } from './EvidenceNotes'
import { EvidencePanel } from './EvidencePanel'
import { PoliceReportForm } from './PoliceReportForm'

const SHA = 'ab'.repeat(32)
const photo: EvidenceItem = {
  id: 'E1', kind: 'photo', filename: 'IMG.jpg', note: null, text: null, mime: 'image/jpeg', size: 1000, sha256: SHA,
  received_at: '2026-12-10T00:00:00Z', preview: 'original', exif: { taken_at: '2026-11-10T08:15:00', gps: true, fields: 3 },
  annotation: null, status_note: null, time_check: { status: 'mismatch', hours_from_crash: -240, crash_time_source: 'user' },
}
const CODES = { factors: { '37': 'Failed to Yield ROW - Turning Left', '44': 'Followed Too Closely' }, weather: { '1': 'Clear' },
  light: { '1': 'Daylight' }, surface: { '1': 'Dry', '2': 'Wet' }, factor_rule: { '37': 'left_turn_yield' }, source: 'CR-3CS 4/1/2023' }

let calls: { url: string; init?: RequestInit }[] = []
beforeEach(() => {
  calls = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    calls.push({ url, init })
    if (url.endsWith('/evidence') && (!init || init.method === undefined || init.method === 'GET'))
      return new Response(JSON.stringify({ crash_time: { value: '2026-11-20T08:15:00', source: 'user' }, items: [photo] }))
    if (url.endsWith('/evidence') && init?.method === 'POST') return new Response(JSON.stringify({ ...photo, id: 'E2' }), { status: 201 })
    if (url.includes('/evidence/E1') && init?.method === 'DELETE') return new Response(JSON.stringify({ deleted: 'E1' }))
    if (url.endsWith('/cr3-codes')) return new Response(JSON.stringify(CODES))
    if (url.endsWith('/prefill')) return new Response(JSON.stringify({
      text_source: 'pdf_text_layer', text: 'SAMPLE', note: 'Suggestions only.',
      draft: { units: [{ unit: 1, vehicle: null, contributing: [37], may_have_contributed: [] }], charges: [], narrative: 'UNIT 1 TURNED LEFT',
        diagram: '', weather: 1, light: null, surface: null, crash_time: '2026-11-20T08:15:00' },
      fields: [{ path: 'units[0].contributing', value: [37], snippet: 'Contributing Factors Unit 1: 37', confirmed: false },
        { path: 'narrative', value: 'UNIT 1 TURNED LEFT', snippet: "Investigator's Narrative: UNIT 1 TURNED LEFT", confirmed: false }],
    }))
    return new Response('{}')
  })
})
afterEach(() => vi.restoreAllMocks())

describe('CarDiagram', () => {
  it('picks the clicked damage zone', () => {
    const onPick = vi.fn()
    render(<CarDiagram value="front" onPick={onPick} />)
    fireEvent.click(screen.getByRole('button', { name: 'Damage zone rear left' }))
    expect(onPick).toHaveBeenCalledWith('rear_left')
    expect(screen.getByRole('button', { name: 'Damage zone front' })).toHaveAttribute('aria-pressed', 'true')
  })
})

describe('EvidencePanel', () => {
  it('says uploads stay on this machine, lists each item with its hash and flags an EXIF time far from the crash', async () => {
    render(<EvidencePanel caseId="c1" onChanged={vi.fn()} />)
    expect(screen.getByText(/stay on this machine/i)).toBeInTheDocument()
    const row = await screen.findByRole('listitem', { name: /Evidence E1/ })
    expect(within(row).getByText(SHA)).toBeInTheDocument()
    expect(within(row).getByText(/240 h before the crash/)).toBeInTheDocument()
    expect(within(row).getByText(/GPS/)).toBeInTheDocument()
  })

  it('uploads with the chosen type and note', async () => {
    const onChanged = vi.fn()
    render(<EvidencePanel caseId="c1" onChanged={onChanged} />)
    await screen.findByRole('listitem', { name: /Evidence E1/ })
    fireEvent.change(screen.getByLabelText('Evidence type'), { target: { value: 'police_report' } })
    fireEvent.change(screen.getByLabelText('Note (optional)'), { target: { value: 'from records' } })
    fireEvent.change(screen.getByLabelText('File'), { target: { files: [new File(['%PDF-1.4'], 'r.pdf', { type: 'application/pdf' })] } })
    fireEvent.click(screen.getByRole('button', { name: 'Add evidence' }))
    await waitFor(() => expect(onChanged).toHaveBeenCalled())
    const post = calls.find((c) => c.init?.method === 'POST')!
    const body = post.init!.body as FormData
    expect(body.get('kind')).toBe('police_report')
    expect(body.get('note')).toBe('from records')
  })

  it('asks before deleting and only then deletes', async () => {
    const onChanged = vi.fn()
    render(<EvidencePanel caseId="c1" onChanged={onChanged} />)
    const row = await screen.findByRole('listitem', { name: /Evidence E1/ })
    fireEvent.click(within(row).getByRole('button', { name: 'Delete' }))
    expect(calls.some((c) => c.init?.method === 'DELETE')).toBe(false)
    fireEvent.click(within(row).getByRole('button', { name: 'Yes, delete E1' }))
    await waitFor(() => expect(calls.some((c) => c.init?.method === 'DELETE' && c.url.includes('confirm=true'))).toBe(true))
    await waitFor(() => expect(onChanged).toHaveBeenCalled())
  })

  it('offers the export with personal data redacted unless included', async () => {
    render(<EvidencePanel caseId="c1" onChanged={vi.fn()} />)
    await screen.findByRole('listitem', { name: /Evidence E1/ })
    const link = screen.getByRole('link', { name: /Export report/ })
    expect(link.getAttribute('href')).toBe('/api/cases/c1/export')
    fireEvent.click(screen.getByLabelText(/Include personal data/))
    expect(link.getAttribute('href')).toBe('/api/cases/c1/export?include_personal=true')
  })
})

describe('PoliceReportForm', () => {
  it('pre-fill only suggests: a field changes when the user accepts it, and saving sends the confirmed form', async () => {
    const onSave = vi.fn()
    render(<PoliceReportForm caseId="c1" itemId="E3" initial={null} onSave={onSave} onCancel={vi.fn()} />)
    fireEvent.click(await screen.findByRole('button', { name: 'Pre-fill from the report' }))
    const sug = await screen.findByRole('listitem', { name: /Suggestion units\[0\]\.contributing/ })
    expect(screen.getByLabelText("Investigator's narrative")).toHaveValue('') // not applied yet
    fireEvent.click(within(sug).getByRole('button', { name: 'Use' }))
    fireEvent.click(within(await screen.findByRole('listitem', { name: /Suggestion narrative/ })).getByRole('button', { name: 'Use' }))
    expect(screen.getByLabelText("Investigator's narrative")).toHaveValue('UNIT 1 TURNED LEFT')
    fireEvent.change(screen.getByLabelText('Unit 1 is vehicle'), { target: { value: 'B' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save report' }))
    expect(onSave).toHaveBeenCalledWith(expect.objectContaining({
      units: expect.arrayContaining([expect.objectContaining({ unit: 1, vehicle: 'B', contributing: [37] })]),
      narrative: 'UNIT 1 TURNED LEFT',
    }))
  })
})

const VERDICT_PART: Pick<Verdict, 'split' | 'video_only' | 'conflicts' | 'corroborations' | 'fired_rules'> = {
  split: { A: 0.2, B: 0.8 },
  video_only: { status: 'insufficient_evidence', split: null, confidence_level: 'normal' },
  conflicts: [{ fact_type: 'contact_point', driver: 'A', evidence_id: 'E1', source: 'photo', evidence_value: 'rear', video_value: 'front', video_fact: 'F7' }],
  corroborations: [{ fact_type: 'finding', rule_id: 'left_turn_yield', driver: 'B', evidence_id: 'E2', source: 'police_report' }],
  fired_rules: [{ rule_id: 'red_light', title: 'Ran a red light', statute: '§ 544.007', statute_url: '#', charges: 'B', primary: true, weight: 0.9,
    confidence: 0.75, causation: 1, contribution: 0.68, explanation: 'x', fact_ids: ['E2.1'], basis: 'evidence',
    basis_note: 'finding based on police report, not measured from video (evidence E2)' }],
}

describe('EvidenceNotes', () => {
  it('shows what the evidence changed, the conflict with both values, and the agreement', () => {
    const onDispute = vi.fn()
    render(<EvidenceNotes verdict={VERDICT_PART} onDisputeWith={onDispute} />)
    expect(screen.getByText(/Video alone: insufficient evidence/)).toBeInTheDocument()
    expect(screen.getByText(/With the evidence: A 20% · B 80%/)).toBeInTheDocument()
    expect(screen.getByText(/Ran a red light \(B\)/)).toBeInTheDocument()
    const c = screen.getByRole('listitem', { name: /Conflict about where the damage is, driver A/ })
    expect(within(c).getByText(/photo says rear/)).toBeInTheDocument()
    expect(within(c).getByText(/video measured front/)).toBeInTheDocument()
    fireEvent.click(within(c).getByRole('button', { name: /Dispute the video/ }))
    expect(onDispute).toHaveBeenCalledWith('F7', 'E1')
    expect(screen.getByText(/The police report agrees: failed to yield on a left turn \(driver B\)/)).toBeInTheDocument()
  })
})

describe('RuleCard', () => {
  it('says when a rule rests on evidence, not the video', () => {
    render(<RuleCard index={1} rule={VERDICT_PART.fired_rules[0]} facts={[]} onJump={vi.fn()} onDispute={vi.fn()} />)
    expect(screen.getByRole('note')).toHaveTextContent('based on police report, not measured from video')
  })
})

describe('FactsTable with evidence facts', () => {
  it('labels a fact from outside the video by its source, never as measured', async () => {
    const { FactsTable } = await import('../FactsTable')
    render(<FactsTable onJump={vi.fn()} onDispute={vi.fn()} facts={[{
      id: 'E1.1', actor: 'A', type: 'speed_over_limit', t: 4, value: { limit_mph: 35 }, confidence: 0.7, source: 'photo',
      evidence: { evidence_id: 'E1', label: 'based on photo, not measured from video' }, status: 'measured', alternative: null,
    }]} />)
    const row = screen.getByRole('button', { name: /Dispute speed over the limit, driver A in table/ }).closest('tr')!
    expect(within(row).getByText(/based on photo, not measured from video \(evidence E1\)/)).toBeInTheDocument()
    expect(within(row).queryByText(/^measured$/)).not.toBeInTheDocument()
  })
})
