import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { SampleBadges } from './SampleBadges'

describe('SampleBadges', () => {
  it('counts the samples behind a fact by how each was known, in square mono badges', () => {
    render(<SampleBadges evidence={{ samples: { measured: 17, interpolated: 34, assumed: 0 } }} />)
    expect(screen.getByText('MEASURED 17')).toHaveClass('font-mono')
    expect(screen.getByText('FILLED IN 34')).toBeInTheDocument()
    expect(screen.queryByText(/ASSUMED/)).toBeNull() // zero counts are left out
  })
  it('shows nothing for a fact without sample counts (outside evidence, impact type)', () => {
    const { container } = render(<SampleBadges evidence={{}} />)
    expect(container).toBeEmptyDOMElement()
  })
})
