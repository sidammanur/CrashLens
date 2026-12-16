import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { Recovery } from '../types'
import { SplitBar } from './SplitBar'

const recovery: Recovery = {
  user_vehicle: 'A', fault_pct: 9, barred: false, recoverable_pct: 91,
  explanation: 'At 9% responsibility, you could recover about 91% of your damages.',
  statute: 'Tex. Civ. Prac. & Rem. Code § 33.001',
  statute_url: 'https://statutes.capitol.texas.gov/Docs/CP/htm/CP.33.htm#33.001',
}

describe('SplitBar', () => {
  it('renders both percentages, the range, the 50% line and the recovery sentence', () => {
    render(<SplitBar split={{ A: 0.09, B: 0.91 }} range={{ A: [0.04, 0.16], B: [0.84, 0.96] }} recovery={recovery} />)
    expect(screen.getByTestId('pct-a')).toHaveTextContent('A 9%')
    expect(screen.getByTestId('pct-b')).toHaveTextContent('B 91%')
    expect(screen.getByRole('img')).toHaveAccessibleName('Driver A 9 percent, Driver B 91 percent')
    expect(screen.getByText(/A 4–16%/)).toBeInTheDocument()
    expect(screen.getByTestId('fifty-line')).toBeInTheDocument()
    expect(screen.getByText(/could recover about 91%/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /33\.001/ })).toHaveAttribute('rel', 'noopener noreferrer')
  })

  it('heads the split with who is likely primarily responsible, and says so plainly when it is even', () => {
    const { unmount } = render(<SplitBar split={{ A: 0.09, B: 0.91 }} range={null} recovery={null} />)
    expect(screen.getByRole('heading', { name: 'B is likely primarily responsible' })).toBeInTheDocument()
    unmount()
    render(<SplitBar split={{ A: 0.5, B: 0.5 }} range={null} recovery={null} />)
    expect(screen.getByRole('heading', { name: 'Shared equally' })).toBeInTheDocument()
  })

  it('shows an explicit insufficient-evidence state instead of a fake 50/50', () => {
    render(<SplitBar split={null} range={null} recovery={null} />)
    expect(screen.getByText('Insufficient evidence')).toBeInTheDocument()
    expect(screen.queryByTestId('pct-a')).not.toBeInTheDocument()
    expect(screen.queryByText(/50%/)).not.toBeInTheDocument()
  })
})

describe('SplitBar low confidence', () => {
  it('labels a split built on weak evidence and lists why', () => {
    render(<SplitBar split={{ A: 0, B: 1 }} range={{ A: [0, 0.5], B: [0.5, 1] }} recovery={null}
                     lowConfidence={['the evidence for a primary violation is weak (0.19; a confident split needs 0.30)']} />)
    expect(screen.getByText('B likely primarily responsible: low confidence')).toBeInTheDocument()
    expect(screen.getByText(/evidence for a main violation is weak \(0.19, where 0.30 is needed/)).toBeInTheDocument()
  })
})
