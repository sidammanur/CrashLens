import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { LanesField, LanesPanel } from './LanesPanel'
import { CorrectionsLog } from './LocationPanel'

describe('LanesField (calibration: suggested from the paint, the user confirms)', () => {
  it('shows the suggestion and why, and lets the user pick another count', () => {
    const onChange = vi.fn()
    render(<LanesField value={2} suggestion={{ suggested: 2, certain: true, reason: 'Found the centre line and the far edge: 2 lanes in your direction.' }} onChange={onChange} />)
    expect(screen.getByLabelText('Lanes in your direction')).toHaveValue('2')
    expect(screen.getByText(/Found the centre line/)).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Lanes in your direction'), { target: { value: '1' } })
    expect(onChange).toHaveBeenCalledWith(1)
  })

  it('asks the user to check an uncertain suggestion (a lower bound)', () => {
    render(<LanesField value={1} suggestion={{ suggested: 1, certain: false, reason: 'No centre line (yellow paint) found to the left: at least 1 lane. Please check.' }} onChange={() => {}} />)
    expect(screen.getByText(/Please check/)).toBeInTheDocument()
    expect(screen.getByText(/at least/)).toBeInTheDocument()
  })
})

describe('LanesPanel (results: an audited correction)', () => {
  it('re-runs only when the count changed, and says what it re-runs', () => {
    const onRerun = vi.fn()
    render(<LanesPanel current={2} busy={false} onRerun={onRerun} />)
    const button = screen.getByRole('button', { name: 'Re-run with this many lanes' })
    expect(button).toBeDisabled()
    fireEvent.change(screen.getByLabelText('Lanes each way'), { target: { value: '1' } })
    fireEvent.click(button)
    expect(onRerun).toHaveBeenCalledWith(1)
    expect(screen.getByText(/no re-detection/i)).toBeInTheDocument()
  })

  it('shows its loading state', () => {
    render(<LanesPanel current={2} busy onRerun={() => {}} />)
    expect(screen.getByRole('button', { name: /Re-running/ })).toBeDisabled()
  })

  it('a lanes correction is listed in the corrections log', () => {
    render(<CorrectionsLog corrections={[{
      kind: 'lanes_per_dir', old: 2, new: 1, at: '2026-12-17T10:00:00Z', label: 'Lanes each way: 2 → 1',
      before: { status: 'ok', split: { A: 0.1, B: 0.9 } }, after: { status: 'ok', split: { A: 0.2, B: 0.8 } },
    }]} />)
    expect(screen.getByText('Lanes each way: 2 → 1')).toBeInTheDocument()
  })
})
