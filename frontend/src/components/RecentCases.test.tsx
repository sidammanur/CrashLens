import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { rememberUpload } from '../lib/myCases'
import { RecentCases } from './RecentCases'

const meta = (case_id: string, sample = false) => ({
  case_id, sample, evidence_sha256: 'a', received_at: '2026-12-17T10:00:00Z', location_type: 'multilane_road', user_vehicle: 'A',
})

beforeEach(() => window.localStorage.clear())
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllEnvs() })

describe('Earlier cases: only this browser’s own uploads', () => {
  it('lists the cases uploaded from this browser, not other runs in the data folder (evals, tests, other browsers) or samples', async () => {
    rememberUpload('mine1')
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify(
      [meta('mine1'), meta('someone-elses'), meta('eval-run'), meta('sample-red-light', true)]), { status: 200 }))
    render(<RecentCases onOpen={() => {}} />)
    expect(await screen.findByText('mine1')).toBeInTheDocument()
    expect(screen.queryByText('someone-elses')).toBeNull()
    expect(screen.queryByText('sample-red-light')).toBeNull()
    expect(screen.getByText('Earlier cases (1)')).toBeInTheDocument()
  })

  it('a fresh browser has no history', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify([meta('a'), meta('b')]), { status: 200 }))
    render(<RecentCases onOpen={() => {}} />)
    expect(await screen.findByText('None yet.')).toBeInTheDocument()
  })

  it('a case removed from the data folder drops out of the list', async () => {
    rememberUpload('gone')
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('[]', { status: 200 }))
    render(<RecentCases onOpen={() => {}} />)
    expect(await screen.findByText('None yet.')).toBeInTheDocument()
  })
})
