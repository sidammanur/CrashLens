import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { HowItWorksPage } from './HowItWorksPage'

describe('HowItWorksPage validation', () => {
  it('shows the current harness figures with their source, and the known limitation beside them', () => {
    render(<HowItWorksPage />)
    expect(screen.getByText('733 correct, 2,461 undecided, 6 wrong driver (0.19 %)')).toBeInTheDocument()
    expect(screen.getAllByText('results/fault_noise_45e2753.md').length).toBeGreaterThan(0)
    const note = screen.getByRole('note', { name: 'Known limitation' })
    expect(note).toHaveTextContent(/rear-end/)
    expect(note).toHaveTextContent(/up to 10 of 200/)
    expect(note).toHaveTextContent(/up to 16 of 200/)
  })
})
