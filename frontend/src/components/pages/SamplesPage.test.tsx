import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { SamplesPage } from './SamplesPage'

vi.mock('../viewer/SampleViewer', () => ({ SampleViewer: () => <section aria-label="Sample viewer" /> }))

describe('SamplesPage (?page=samples)', () => {
  it('a heading, what the samples are, and the viewer', () => {
    render(<SamplesPage />)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Samples')
    expect(screen.getByText(/rendered in Blender/)).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Sample viewer' })).toBeInTheDocument()
  })
})
