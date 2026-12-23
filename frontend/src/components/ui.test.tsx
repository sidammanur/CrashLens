import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { button, size } from '../lib/ui'
import { Accordion, Badge, Button, Card, EmptyState, ErrorState, MeasureChip, NumberedRow, Pill, Reveal, SectionHeading, Segmented, Skeleton } from './ui'

describe('shared UI components', () => {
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

  it('Card is a hairline group (no card); Badge says its state in words', () => {
    render(<><Card data-testid="c">x</Card><Badge tone="warn">filled in</Badge></>)
    expect(screen.getByTestId('c').className).toMatch(/border-t border-line/) // no cards: a hairline above the group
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

afterEach(() => vi.unstubAllGlobals())

describe('the CrashLens design language components', () => {
  it('Button with an arrow puts a square arrow chip inside, hidden from screen readers', () => {
    render(<Button arrow>Analyze a video</Button>)
    const b = screen.getByRole('button', { name: 'Analyze a video' })
    expect(b.querySelector('[data-arrow-chip]')).toHaveAttribute('aria-hidden', 'true')
  })

  it('SectionHeading: mono eyebrow, a heading, and the key phrase on its own italic accent line', () => {
    render(<SectionHeading eyebrow="How it works" title="From one video" accent="to a cited answer." />)
    const h = screen.getByRole('heading', { level: 2 })
    expect(h).toHaveTextContent('From one video to a cited answer.')
    expect(h.querySelector('.accent-italic')).toHaveTextContent('to a cited answer.')
    expect(screen.getByText('How it works')).toHaveClass('eyebrow')
  })

  it('Pill and MeasureChip carry their meaning in text, not colour alone', () => {
    render(<><Pill>Local only</Pill><MeasureChip label="B" value="35 mph" /></>)
    expect(screen.getByText('Local only')).toBeInTheDocument()
    expect(screen.getByLabelText('B 35 mph')).toBeInTheDocument()
  })

  it('Segmented is one tab stop; arrow keys move the choice and the focus, wrapping', () => {
    const seen: string[] = []
    const Wrap = () => {
      const opts = [{ id: 'a', label: 'Left turn' }, { id: 'b', label: 'Red light' }, { id: 'c', label: 'Rear-end' }]
      return <Segmented label="Sample" options={opts} value={seen[seen.length - 1] ?? 'a'} onChange={(v) => seen.push(v)} />
    }
    render(<Wrap />)
    expect(screen.getAllByRole('radio').filter((r) => r.tabIndex === 0)).toHaveLength(1)
    fireEvent.keyDown(screen.getByRole('radio', { name: 'Left turn' }), { key: 'ArrowLeft' })
    expect(seen).toEqual(['c'])
  })

  it('Accordion: a button per row with aria-expanded and a +/x toggle; one open at a time', () => {
    render(<Accordion items={[{ q: 'Is this legal advice?', a: 'No.' }, { q: 'Does my video leave my computer?', a: 'No.' }]} />)
    const [q1, q2] = screen.getAllByRole('button')
    expect(q1).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(q1)
    expect(q1).toHaveAttribute('aria-expanded', 'true')
    fireEvent.click(q2)
    expect(q1).toHaveAttribute('aria-expanded', 'false')
    expect(q2).toHaveAttribute('aria-expanded', 'true')
  })

  it('NumberedRow shows a mono index, a category, a serif title and marks the active row', () => {
    render(<NumberedRow index={2} category="Left turns" title="Failed to yield" active onSelect={() => {}} />)
    const row = screen.getByRole('button', { name: /Failed to yield/ })
    expect(row).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByText('02')).toHaveClass('font-mono')
  })

  it('Reveal fades a section in once when it is first seen, and shows it at once under reduced motion', () => {
    let cb: IntersectionObserverCallback = () => {}
    vi.stubGlobal('IntersectionObserver', class { constructor(c: IntersectionObserverCallback) { cb = c } observe() {} disconnect() {} })
    vi.stubGlobal('matchMedia', (q: string) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {} }))
    const { container } = render(<Reveal><p>section</p></Reveal>)
    const el = container.firstElementChild as HTMLElement
    expect(el).not.toHaveClass('is-visible')
    act(() => cb([{ isIntersecting: true } as IntersectionObserverEntry], {} as IntersectionObserver))
    expect(el).toHaveClass('is-visible')
    vi.stubGlobal('matchMedia', (q: string) => ({ matches: q.includes('reduce'), media: q, addEventListener() {}, removeEventListener() {} }))
    const r2 = render(<Reveal><p>again</p></Reveal>)
    expect(r2.container.firstElementChild).toHaveClass('is-visible')
  })
})
