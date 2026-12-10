import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { TypeChangeSummary, VehicleTypesPanel } from './VehicleTypesPanel'

const TYPES = [
  { id: 'compact_sedan', label: 'Compact / sedan', length_m: 4.5, width_m: 1.8, height_m: 1.45, model: 'kenney/sedan.glb', articulated: false },
  { id: 'semi_trailer', label: 'Semi with trailer', length_m: 21, width_m: 2.59, height_m: 4.1, model: 'procedural', articulated: true },
  { id: 'bus', label: 'Bus', length_m: 12.2, width_m: 2.59, height_m: 3.2, model: 'procedural', articulated: false },
]

describe('VehicleTypesPanel', () => {
  it('shows both vehicles’ types and re-runs only when one changed', () => {
    const onRerun = vi.fn()
    render(<VehicleTypesPanel types={TYPES} current={{ A: 'car', B: 'compact_sedan' }} busy={false} onRerun={onRerun} />)
    expect(screen.getByLabelText('Vehicle A type')).toHaveValue('compact_sedan') // a legacy id shows as its type
    const button = screen.getByRole('button', { name: 'Re-run with these types' })
    expect(button).toBeDisabled()
    fireEvent.change(screen.getByLabelText('Vehicle A type'), { target: { value: 'semi_trailer' } })
    fireEvent.click(button)
    expect(onRerun).toHaveBeenCalledWith({ vehicle_type: 'semi_trailer' })
    expect(screen.getByText(/no re-detection/i)).toBeInTheDocument()
  })
})

describe('TypeChangeSummary', () => {
  it('shows what changed and the verdict before and after', () => {
    render(<TypeChangeSummary types={TYPES} change={{
      at: '2026-12-10T00:00:00Z', stage: 'done',
      changed: { A: ['compact_sedan', 'semi_trailer'], B: ['compact_sedan', 'compact_sedan'] },
      before: { status: 'ok', split: { A: 0.1, B: 0.9 }, split_range: null, confidence_level: 'normal', fired: ['left_turn_yield:B'] },
      after: { status: 'insufficient_evidence', split: null, split_range: null, confidence_level: 'normal', fired: [] },
    }} />)
    expect(screen.getByText(/A: Compact \/ sedan → Semi with trailer/)).toBeInTheDocument()
    expect(screen.queryByText(/B: /)).not.toBeInTheDocument() // unchanged
    expect(screen.getByText(/Before: A 10% · B 90%/)).toBeInTheDocument()
    expect(screen.getByText(/Now: insufficient evidence/)).toBeInTheDocument()
  })
})
