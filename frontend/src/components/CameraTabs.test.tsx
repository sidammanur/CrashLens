import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import { useReplay } from '../store'
import { CameraTabs } from './CameraTabs'

beforeEach(() => useReplay.getState().setCamera('top'))

describe('CameraTabs', () => {
  it('is one tab stop; arrow keys move the choice and the focus, wrapping at the ends (WAI-ARIA radio group)', () => {
    render(<CameraTabs />)
    const radios = screen.getAllByRole('radio')
    expect(radios.filter((r) => r.tabIndex === 0)).toHaveLength(1)
    const top = screen.getByRole('radio', { name: 'Top-down' })
    top.focus()
    fireEvent.keyDown(top, { key: 'ArrowRight' })
    const chase = screen.getByRole('radio', { name: 'Chase' })
    expect(chase).toHaveAttribute('aria-checked', 'true')
    expect(document.activeElement).toBe(chase)
    fireEvent.keyDown(chase, { key: 'ArrowLeft' })
    fireEvent.keyDown(screen.getByRole('radio', { name: 'Top-down' }), { key: 'ArrowLeft' })
    expect(screen.getByRole('radio', { name: 'Orbit' })).toHaveAttribute('aria-checked', 'true')
    expect(useReplay.getState().camera).toBe('orbit')
  })
})
