import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { Fact } from '../types'
import { DisputeDialog } from './DisputeDialog'

const f4: Fact = {
  id: 'F4', actor: 'B', type: 'signal_state_at_entry', t: 2.1,
  value: { signal_state: 'green' }, confidence: 0.8, source: 'video', evidence: {},
  status: 'measured', alternative: null,
}

describe('DisputeDialog', () => {
  it('is a labelled modal, focuses its first field, and closes on Escape', async () => {
    const onClose = vi.fn()
    render(<DisputeDialog fact={f4} onClose={onClose} onSubmit={vi.fn()} />)
    const dialog = screen.getByRole('dialog', { name: /dispute: the light on entry/i })
    expect(dialog).toHaveAttribute('aria-modal', 'true')
    expect(screen.getByLabelText('Light colour')).toHaveFocus()
    fireEvent.keyDown(dialog, { key: 'Escape' })
    expect(onClose).toHaveBeenCalled()
  })

  it('submits only the changed fields with the chosen evidence type and note', async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)
    render(<DisputeDialog fact={f4} onClose={vi.fn()} onSubmit={onSubmit} />)
    fireEvent.change(screen.getByLabelText('Light colour'), { target: { value: 'green_arrow' } })
    fireEvent.change(screen.getByLabelText('Evidence you have'), { target: { value: 'photo' } })
    fireEvent.change(screen.getByLabelText(/note/i), { target: { value: 'it had an arrow' } })
    fireEvent.click(screen.getByRole('button', { name: /submit dispute/i }))
    expect(onSubmit).toHaveBeenCalledWith({
      fact_id: 'F4',
      new_value: { signal_state: 'green_arrow' },
      evidence_type: 'photo',
      note: 'it had an arrow',
    })
  })

  it('refuses to submit when nothing changed, and shows API errors inline', async () => {
    const onSubmit = vi.fn().mockRejectedValue(new Error('422 bad value — POST /x'))
    render(<DisputeDialog fact={f4} onClose={vi.fn()} onSubmit={onSubmit} />)
    fireEvent.click(screen.getByRole('button', { name: /submit dispute/i }))
    expect(screen.getByRole('alert')).toHaveTextContent(/change at least one/i)
    expect(onSubmit).not.toHaveBeenCalled()
    fireEvent.change(screen.getByLabelText('Light colour'), { target: { value: 'red' } })
    fireEvent.click(screen.getByRole('button', { name: /submit dispute/i }))
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('bad value'))
  })

  it('edits numbers and booleans with typed inputs', async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)
    const fact: Fact = { ...f4, id: 'F6', type: 'could_avoid', value: { could_avoid: false, gap_m: 47.6 } }
    render(<DisputeDialog fact={fact} onClose={vi.fn()} onSubmit={onSubmit} />)
    fireEvent.click(screen.getByLabelText('Could have stopped in time'))
    fireEvent.change(screen.getByLabelText('Gap (m)'), { target: { value: '12' } })
    fireEvent.click(screen.getByRole('button', { name: /submit dispute/i }))
    expect(onSubmit.mock.calls[0][0].new_value).toEqual({ could_avoid: true, gap_m: 12 })
  })
})

describe('DisputeDialog number fields', () => {
  const f1: Fact = {
    id: 'F1', actor: 'A', type: 'speed_over_limit', t: 4,
    value: { speed_mph: 41, limit_mph: 35, over_mph: 6 }, confidence: 0.9, source: 'video', evidence: {},
    status: 'measured', alternative: null,
  }

  it('can be cleared while typing and submits a number', async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)
    render(<DisputeDialog fact={f1} onClose={vi.fn()} onSubmit={onSubmit} />)
    const input = screen.getByLabelText('Over (mph)') as HTMLInputElement
    fireEvent.change(input, { target: { value: '' } })
    expect(input.value).toBe('') // no snap-back to 6
    fireEvent.change(input, { target: { value: '12' } })
    fireEvent.click(screen.getByRole('button', { name: /submit dispute/i }))
    await waitFor(() => expect(onSubmit).toHaveBeenCalled())
    expect(onSubmit.mock.calls[0][0].new_value).toEqual({ over_mph: 12 })
  })

  it('treats a cleared field as unchanged', () => {
    const onSubmit = vi.fn()
    render(<DisputeDialog fact={f1} onClose={vi.fn()} onSubmit={onSubmit} />)
    fireEvent.change(screen.getByLabelText('Over (mph)'), { target: { value: '' } })
    fireEvent.click(screen.getByRole('button', { name: /submit dispute/i }))
    expect(onSubmit).not.toHaveBeenCalled()
    expect(screen.getByRole('alert')).toHaveTextContent(/change at least one value/i)
  })
})
