import { render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import sweep from '../../public/landing/hero/gap-sweep.json'
import index from '../../public/samples/index.json'
import redVerdict from '../../public/samples/red-light/verdict.json'
import { Landing } from './Landing'

vi.mock('./road/HeroStage', () => ({ default: () => <div data-testid="stage" /> }))
vi.mock('./viewer/CaseReplay', () => ({ CaseReplay: () => <div data-testid="viewer" /> }))

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async (u: RequestInfo | URL) => {
    const url = String(u)
    if (url.endsWith('gap-sweep.json')) return new Response(JSON.stringify(sweep))
    if (url.endsWith('samples/index.json')) return new Response(JSON.stringify(index))
    if (url.endsWith('verdict.json')) return new Response(JSON.stringify(redVerdict))
    return new Response(JSON.stringify({ vehicles: [], signals: [], impact: { t: 5 }, duration_s: 7 }))
  }))
})
afterEach(() => vi.unstubAllGlobals())

describe('Landing: four blocks (brief section 5)', () => {
  it('hero, samples, how it works, how accurate it is, in that order, and nothing else', () => {
    const { container } = render(<Landing />)
    const blocks = [...container.querySelectorAll('main > section')].map((s) => s.getAttribute('aria-label'))
    expect(blocks).toEqual(['CrashLens', 'Samples', 'How it works', 'How accurate it is'])
  })

  it('samples: one row of names, the viewer once, and one line of what CrashLens concluded', async () => {
    render(<Landing />)
    const samples = screen.getByRole('region', { name: 'Samples' })
    expect(await within(samples).findByRole('radio', { name: 'Left turn across oncoming traffic' })).toHaveAttribute('aria-checked', 'true')
    expect(within(samples).getAllByRole('radio', { name: /traffic|closely|lane change/ })).toHaveLength(index.samples.filter((x) => (x.error?.b_rel_m ?? 9) <= 1).length) // B within 1 m only
    expect(await within(samples).findByTestId('viewer')).toBeInTheDocument()
    expect(await within(samples).findByTestId('sample-outcome')).toHaveTextContent('Driver B is probably mostly at fault. Low confidence.')
  })

  it('how it works: the same frame three times, each with a sentence', () => {
    render(<Landing />)
    const how = screen.getByRole('region', { name: 'How it works' })
    expect(within(how).getAllByRole('img')).toHaveLength(3)
    for (const t of ['As recorded', 'Measured', 'Rebuilt in 3D']) expect(within(how).getByText(t)).toBeInTheDocument()
  })

  it('accuracy: the quotable numbers, simulated clicks and rendered crashes said, and a link to the full results', () => {
    render(<Landing />)
    const acc = screen.getByRole('region', { name: 'How accurate it is' })
    for (const s of ['16 %', '20 to 36 %', '3,200', '2,461', 'simulated', 'rendered']) expect(acc).toHaveTextContent(s)
    expect(within(acc).getByRole('link', { name: 'Full results' })).toHaveAttribute('href', expect.stringContaining('docs/results.md'))
  })

  it('no scroll reveals: nothing starts hidden', () => {
    const { container } = render(<Landing />)
    expect(container.querySelector('[class*="opacity-0"]:not(input)')).toBeNull()
    expect(container.querySelector('[data-reveal]')).toBeNull()
  })
})
