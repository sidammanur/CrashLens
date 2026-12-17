/** Every action that waits on the server says so while it waits (the loading-feedback audit). */
import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from '../api'
import { DisputeLog } from './DisputeLog'
import { FailedPanel } from './FailedPanel'
import { RenderPanel } from './RenderPanel'
import { VehicleTypesPanel } from './VehicleTypesPanel'
import { PoliceReportForm } from './evidence/PoliceReportForm'

afterEach(() => vi.restoreAllMocks())
const never = () => new Promise<never>(() => {})

describe('loading feedback', () => {
  it('retrying a failed case says it is retrying', () => {
    render(<FailedPanel message="x" onHome={() => {}} retry="reingest" onRetry={() => {}} busy />)
    expect(screen.getByRole('button', { name: 'Retrying…' })).toBeDisabled()
  })

  it('re-running with new vehicle types says it is re-running', () => {
    render(<VehicleTypesPanel types={[]} current={{ A: 'compact_sedan', B: 'compact_sedan' }} busy onRerun={() => {}} />)
    expect(screen.getByRole('button', { name: 'Re-running…' })).toBeDisabled()
  })

  it('resetting the disputes says it is resetting', () => {
    render(<DisputeLog disputes={[]} onReset={() => {}} busy />)
    expect(screen.getByRole('button', { name: 'Resetting…' })).toBeDisabled()
  })

  it('starting a Blender render says it is starting', async () => {
    vi.spyOn(api, 'getRender').mockResolvedValue({ state: 'none', available: true, percent: 0 } as never)
    vi.spyOn(api, 'postRender').mockImplementation(never)
    render(<RenderPanel caseId="c1" />)
    fireEvent.click(await screen.findByRole('button', { name: 'Render' }))
    expect(screen.getByRole('button', { name: 'Starting…' })).toBeDisabled()
  })

  it('pre-filling from a police report says it is reading the report', () => {
    vi.spyOn(api, 'cr3Codes').mockImplementation(never)
    vi.spyOn(api, 'prefillEvidence').mockImplementation(never)
    render(<PoliceReportForm caseId="c1" itemId="e1" initial={null} onSave={() => {}} onCancel={() => {}} />)
    fireEvent.click(screen.getByRole('button', { name: 'Pre-fill from the report' }))
    expect(screen.getByRole('button', { name: 'Reading the report…' })).toBeDisabled()
  })
})

describe('loading placeholders', () => {
  it('screens that wait for data show a labelled skeleton in the shape of what is coming, not a "Loading…" line', async () => {
    const { ResultsScreen } = await import('./ResultsScreen')
    const { RecentCases } = await import('./RecentCases')
    vi.spyOn(globalThis, 'fetch').mockImplementation(never)
    const r1 = render(<ResultsScreen caseId="c1" />)
    expect(screen.getByRole('status', { name: 'Loading the case' })).toBeInTheDocument()
    expect(screen.queryByText(/Loading…/)).toBeNull()
    r1.unmount()
    render(<RecentCases onOpen={() => {}} />)
    expect(screen.queryByText(/^Loading…$/)).toBeNull()
  })
})
