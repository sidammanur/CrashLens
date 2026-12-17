import { fireEvent, render, screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import { TopBar } from './TopBar'

beforeEach(() => window.localStorage.clear())

describe('TopBar (announcement + header)', () => {
  it('links to the method, validation, samples, credits and the source, and offers the main action', () => {
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    const nav = screen.getByRole('navigation', { name: 'Site' })
    for (const [name, href] of [['How it works', '?page=how-it-works'], ['Validation', '/#validation'], ['Sample cases', '/#samples'], ['Credits', '?page=credits']])
      expect(within(nav).getByRole('link', { name })).toHaveAttribute('href', href)
    expect(within(nav).getByRole('link', { name: 'GitHub' })).toHaveAttribute('href', 'https://github.com/sidammanur/CrashLens')
    expect(screen.getAllByRole('button', { name: /Analyze a video/ }).length).toBeGreaterThan(0)
  })

  it('announces only something real, and remembers when it is dismissed', () => {
    const { unmount } = render(<TopBar onHome={() => {}} onPick={() => {}} />)
    const bar = screen.getByRole('region', { name: 'Announcement' })
    expect(bar).toHaveTextContent('Validated against KITTI and Argoverse 2 ground truth')
    expect(within(bar).getByRole('link', { name: /See results/ })).toHaveAttribute('href', expect.stringContaining('README.md#'))
    fireEvent.click(within(bar).getByRole('button', { name: 'Dismiss announcement' }))
    expect(screen.queryByRole('region', { name: 'Announcement' })).toBeNull()
    unmount()
    render(<TopBar onHome={() => {}} onPick={() => {}} />)
    expect(screen.queryByRole('region', { name: 'Announcement' })).toBeNull()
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
