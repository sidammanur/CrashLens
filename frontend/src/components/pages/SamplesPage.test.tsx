import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { SamplesPage } from './SamplesPage'

vi.mock('../road/RoadSamples', () => ({ RoadSamples: ({ asPage }: { asPage?: boolean }) => <section aria-label="Samples">{asPage && <h1>Samples</h1>}</section> }))

describe('SamplesPage (?page=samples)', () => {
  it('the landing viewer on its own page, with one Samples heading', () => {
    render(<SamplesPage />)
    expect(screen.getAllByRole('heading', { name: 'Samples' })).toHaveLength(1)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Samples')
    expect(screen.getByRole('region', { name: 'Samples' })).toBeInTheDocument()
  })
})
