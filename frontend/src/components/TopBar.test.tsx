import { fireEvent, render, screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import { TopBar } from './TopBar'

beforeEach(() => window.localStorage.clear())

describe('TopBar (announcement + header)', () => {
  it('links, in order: How it works · Samples · Validation · FAQ · GitHub, and offers the main action', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    const nav = screen.getByRole('navigation', { name: 'Site' })
    expect(within(nav).getAllByRole('link').map((a) => a.textContent)).toEqual(['How it works', 'Samples', 'Validation', 'FAQ', 'GitHub'])
    for (const [name, href] of [['How it works', '/#how-it-works'], ['Samples', '?page=samples'], ['Validation', '/#validation'], ['FAQ', '/#faq']])
      expect(within(nav).getByRole('link', { name })).toHaveAttribute('href', href)
    expect(within(nav).getByRole('link', { name: 'GitHub' })).toHaveAttribute('href', 'https://github.com/sidammanur/CrashLens')
    expect(screen.getAllByRole('button', { name: /Analyze a video/ }).length).toBeGreaterThan(0)
  })

  it('the nav is in the UI face (Manrope), not mono caps, on a solid header with a hairline', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    const link = within(screen.getByRole('navigation', { name: 'Site' })).getByRole('link', { name: 'Validation' })
    expect(link).not.toHaveClass('font-mono')
    expect(link).not.toHaveClass('uppercase')
    expect(screen.getByRole('banner')).toHaveClass('border-b', 'bg-slate-900')
  })

  it('collapses into a menu on small screens: a button that opens and closes the links', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    const menu = screen.getByRole('button', { name: 'Menu' })
    expect(menu).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(menu)
    expect(menu).toHaveAttribute('aria-expanded', 'true')
    expect(within(screen.getByRole('navigation', { name: 'Menu' })).getByRole('link', { name: 'Validation' })).toBeInTheDocument()
  })
})
