import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { TopBar } from './TopBar'

describe('the site header (docs/redesign/kit/mockup/website.html)', () => {
  it('Samples, Results, GitHub, then Analyze a video', () => {
    render(<TopBar onHome={() => {}} />)
    const nav = screen.getByRole('navigation', { name: 'Site' })
    expect(within(nav).getAllByRole('link').map((a) => a.textContent)).toEqual(['Samples', 'Results', 'GitHub', 'Analyze a video'])
    expect(within(nav).getByRole('link', { name: 'Samples' })).toHaveAttribute('href', '?page=samples')
    expect(within(nav).getByRole('link', { name: 'Results' })).toHaveAttribute('href', '/#trials')
    expect(within(nav).getByRole('link', { name: 'GitHub' })).toHaveAttribute('href', 'https://github.com/sidammanur/CrashLens')
  })
  it('the mark goes home', () => {
    render(<TopBar onHome={() => {}} />)
    expect(screen.getByRole('button', { name: 'CrashLens' })).toBeInTheDocument()
  })
})
