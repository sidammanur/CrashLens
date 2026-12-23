import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { OtherTypePicker } from './OtherTypePicker'

const TYPES = [
  { id: 'compact_sedan', label: 'Compact / sedan', length_m: 4.5, width_m: 1.8, height_m: 1.45, model: 'sedan.glb', articulated: false },
  { id: 'box_truck', label: 'Box truck', length_m: 7.5, width_m: 2.59, height_m: 3.5, model: 'box_truck.glb', articulated: false },
  { id: 'semi_trailer', label: 'Semi with trailer', length_m: 21, width_m: 2.59, height_m: 4.1, model: 'semi_trailer.glb', articulated: true },
]
const SUGGESTION = { track: 4, type: 'box_truck', why: "detected as 'truck', box 1.35x as tall as wide: closest to a box truck", cls: 'truck', aspect: 1.35, boxes: 12 }

describe('OtherTypePicker', () => {
  it('shows the suggestion, marked as suggested (no box geometry)', () => {
    render(<OtherTypePicker types={TYPES} suggestion={SUGGESTION} value="box_truck" source="suggested" onChange={vi.fn()} />)
    expect(screen.getByLabelText("What kind of car is it?")).toHaveValue('box_truck')
    expect(screen.queryByText(/as tall as wide/)).toBeNull()
    expect(screen.getByText(/Suggested/)).toBeInTheDocument()
  })

  it('records an override as the user’s choice', () => {
    const onChange = vi.fn()
    render(<OtherTypePicker types={TYPES} suggestion={SUGGESTION} value="box_truck" source="suggested" onChange={onChange} />)
    fireEvent.change(screen.getByLabelText("What kind of car is it?"), { target: { value: 'semi_trailer' } })
    expect(onChange).toHaveBeenCalledWith('semi_trailer', 'user')
  })

  it('lets the user confirm the suggestion as is', () => {
    const onChange = vi.fn()
    render(<OtherTypePicker types={TYPES} suggestion={SUGGESTION} value="box_truck" source="suggested" onChange={onChange} />)
    fireEvent.click(screen.getByRole('button', { name: "That's right" }))
    expect(onChange).toHaveBeenCalledWith('box_truck', 'user')
  })

  it('says when the type is the user’s', () => {
    render(<OtherTypePicker types={TYPES} suggestion={SUGGESTION} value="semi_trailer" source="user" onChange={vi.fn()} />)
    expect(screen.getByText(/Confirmed by you/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: "That's right" })).not.toBeInTheDocument()
  })
})
