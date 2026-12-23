import { fireEvent, render, screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import { TopBar } from './TopBar'

beforeEach(() => window.localStorage.clear())

describe('TopBar (announcement + header)', () => {
  it('links, in order: Samples, How it works, GitHub, and one main action (brief section 5)', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    const nav = screen.getByRole('navigation', { name: 'Site' })
    expect(within(nav).getAllByRole('link').map((a) => a.textContent)).toEqual(['Samples', 'How it works', 'GitHub'])
    for (const [name, href] of [['Samples', '/#samples'], ['How it works', '/#how-it-works']])
      expect(within(nav).getByRole('link', { name })).toHaveAttribute('href', href)
    expect(within(nav).getByRole('link', { name: 'GitHub' })).toHaveAttribute('href', 'https://github.com/sidammanur/CrashLens')
    expect(screen.getAllByRole('button', { name: /Analyze a video/ }).length).toBeGreaterThan(0)
  })

  it('the nav is in Overpass, sentence case, on a solid page-colored header with a hairline', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    const link = within(screen.getByRole('navigation', { name: 'Site' })).getByRole('link', { name: 'How it works' })
    expect(link).toHaveClass('road-label')
    expect(link).not.toHaveClass('uppercase')
    expect(screen.getByRole('banner')).toHaveClass('border-b', 'bg-road-page')
  })

  it('collapses into a menu on small screens: a button that opens and closes the links', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    const menu = screen.getByRole('button', { name: 'Menu' })
    expect(menu).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(menu)
    expect(menu).toHaveAttribute('aria-expanded', 'true')
    expect(within(screen.getByRole('navigation', { name: 'Menu' })).getByRole('link', { name: 'How it works' })).toBeInTheDocument()
  })
  it('hides its button when asked (the local landing, whose hero has the same button)', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} hideAction />)
    expect(screen.queryByRole('button', { name: /Analyze a video/ })).toBeNull()
  })
})
