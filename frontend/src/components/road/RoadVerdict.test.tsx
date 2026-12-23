import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { RoadVerdict } from './RoadVerdict'

const base = { status: 'ok', split: { A: 0, B: 1 }, split_range: { A: [0, 0.5], B: [0.5, 1] }, confidence_level: 'low',
  confidence_reasons: ['Driver B’s light was worked out from driver A’s light'], disclaimer: 'Not legal advice.' }

describe('RoadVerdict: the results page opens with the verdict as a sentence', () => {
  it('the sentence as the heading, the range beside it, the low-confidence reason once, no big percentage', () => {
    render(<RoadVerdict verdict={base as never} details={<p>speeds</p>} />)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Driver B is probably mostly at fault. Low confidence.')
    expect(screen.getByText('B 50–100 %')).toBeInTheDocument()
    expect(screen.getByText(/worked out from driver A’s light/)).toBeInTheDocument()
    expect(screen.queryByText(/^100$/)).toBeNull()
  })
  it('the split bar, speeds and the disclaimer sit in one closed section', () => {
    render(<RoadVerdict verdict={base as never} details={<p>speeds</p>} />)
    const more = screen.getByText('Speeds and recovery').closest('details')!
    expect(more).not.toHaveAttribute('open')
    expect(more).toHaveTextContent('speeds')
    expect(more).toHaveTextContent('Not legal advice.')
  })
})
