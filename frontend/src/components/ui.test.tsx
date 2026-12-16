import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { button, size } from '../lib/ui'
import { Badge, Button, Card, EmptyState, ErrorState, Skeleton } from './ui'

describe('shared UI components (design B)', () => {
  it('Button: one recipe per variant and size, a visible focus ring, never a one-off style', () => {
    render(<><Button>Save</Button><Button variant="secondary" size="lg" disabled>Cancel</Button></>)
    const save = screen.getByRole('button', { name: 'Save' })
    expect(save.className).toContain(button.primary)
    expect(save.className).toContain(size.md)
    expect(save.className).toMatch(/focus-visible:outline-accent/)
    expect(save).toHaveAttribute('type', 'button') // never submits a form by accident
    const cancel = screen.getByRole('button', { name: 'Cancel' })
    expect(cancel.className).toContain(button.secondary)
    expect(cancel).toBeDisabled()
  })

  it('Card is the one surface style; Badge says its state in words', () => {
    render(<><Card data-testid="c">x</Card><Badge tone="warn">filled in</Badge></>)
    expect(screen.getByTestId('c').className).toMatch(/rounded-lg .*shadow-hair/)
    expect(screen.getByText('filled in')).toBeInTheDocument()
  })

  it('ErrorState is announced and always offers a next step; EmptyState explains the emptiness', () => {
    render(<><ErrorState title="Upload failed" next="Check the file is an .mp4 and try again." />
      <EmptyState title="No evidence yet" body="Add a photo or a police report." /></>)
    const alert = screen.getByRole('alert')
    expect(alert).toHaveTextContent('Upload failed')
    expect(alert).toHaveTextContent('try again')
    expect(screen.getByText('No evidence yet')).toBeInTheDocument()
  })

  it('Skeleton is a labelled loading placeholder, hidden from the reading order', () => {
    render(<Skeleton label="Loading case" className="h-8" />)
    expect(screen.getByRole('status', { name: 'Loading case' })).toBeInTheDocument()
  })
})
