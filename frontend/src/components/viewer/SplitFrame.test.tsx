import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { useState } from 'react'
import { SplitFrame } from './SplitFrame'

function Harness() {
  const [split, setSplit] = useState(50)
  return <SplitFrame split={split} onSplit={setSplit} left={<p>left</p>} right={<p>right</p>} />
}

describe('SplitFrame (Compare: footage left, reconstruction right)', () => {
  it('shows both, clips the right layer at the divider, and moves with the keyboard', () => {
    render(<Harness />)
    expect(screen.getByText('left')).toBeInTheDocument()
    const right = screen.getByText('right').parentElement!
    expect(right.style.clipPath).toBe('inset(0 0 0 50%)')
    const divider = screen.getByRole('slider', { name: 'Split between the footage and the reconstruction' })
    fireEvent.keyDown(divider, { key: 'ArrowRight', shiftKey: true })
    expect(divider).toHaveAttribute('aria-valuenow', '60')
    expect(right.style.clipPath).toBe('inset(0 0 0 60%)')
    fireEvent.keyDown(divider, { key: 'End' })
    expect(divider).toHaveAttribute('aria-valuenow', '95')
  })
})
