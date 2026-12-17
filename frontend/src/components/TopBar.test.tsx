import { fireEvent, render, screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import { TopBar } from './TopBar'

beforeEach(() => window.localStorage.clear())

describe('TopBar (announcement + header)', () => {
  it('links to the method, validation, samples, credits and the source, and offers the main action', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    const nav = screen.getByRole('navigation', { name: 'Site' })
    for (const [name, href] of [['How it works', '?page=how-it-works'], ['Validation', '/#validation'], ['Samples', '/#samples'], ['Evidence', '?page=how-it-works#evidence'], ['Credits', '?page=credits']])
      expect(within(nav).getByRole('link', { name })).toHaveAttribute('href', href)
    expect(within(nav).getByRole('link', { name: 'GitHub' })).toHaveAttribute('href', 'https://github.com/sidammanur/CrashLens')
    expect(screen.getAllByRole('button', { name: /Analyze a video/ }).length).toBeGreaterThan(0)
  })

  it('the nav is the mono system layer, on a solid header with a hairline', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    expect(within(screen.getByRole('navigation', { name: 'Site' })).getByRole('link', { name: 'Validation' })).toHaveClass('font-mono', 'uppercase')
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
