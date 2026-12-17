import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { CorrectionsLog, LocationPanel } from './LocationPanel'

describe('LocationPanel', () => {
  it('re-runs only when the location changed, and says what it re-runs', () => {
    const onRerun = vi.fn()
    render(<LocationPanel current="intersection_signal" busy={false} onRerun={onRerun} />)
    const select = screen.getByLabelText('Location type')
    expect(select).toHaveValue('intersection_signal')
    const button = screen.getByRole('button', { name: 'Re-run with this location' })
    expect(button).toBeDisabled()
    fireEvent.change(select, { target: { value: 'multilane_road' } })
    fireEvent.click(button)
    expect(onRerun).toHaveBeenCalledWith('multilane_road')
    expect(screen.getByText(/no re-detection/i)).toBeInTheDocument()
  })

  it('shows its loading state while the re-run is being requested', () => {
    render(<LocationPanel current="intersection_signal" busy onRerun={() => {}} />)
    expect(screen.getByRole('button', { name: /Re-running/ })).toBeDisabled()
  })
})

describe('CorrectionsLog', () => {
  it('lists each correction with the verdict before and after', () => {
    render(<CorrectionsLog corrections={[{
      kind: 'location_type', old: 'intersection_signal', new: 'multilane_road', at: '2026-12-17T10:00:00Z',
      label: 'Location type: intersection with traffic lights → multi-lane road',
      before: { status: 'insufficient_evidence', split: null },
      after: { status: 'ok', split: { A: 0.2, B: 0.8 } },
    }]} />)
    expect(screen.getByText('Location type: intersection with traffic lights → multi-lane road')).toBeInTheDocument()
    expect(screen.getByText(/Before: no split/)).toBeInTheDocument()
    expect(screen.getByText(/After: A 20% · B 80%/)).toBeInTheDocument()
  })

  it('shows nothing when there were no corrections', () => {
    const { container } = render(<CorrectionsLog corrections={[]} />)
    expect(container).toBeEmptyDOMElement()
  })
})
