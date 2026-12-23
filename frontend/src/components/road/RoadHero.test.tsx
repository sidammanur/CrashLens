import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import sweep from '../../../public/landing/hero/gap-sweep.json'
import { RoadHero } from './RoadHero'

vi.mock('./HeroStage', () => ({ default: () => <div data-testid="stage" /> }))

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async (u: RequestInfo | URL) => {
    const url = String(u)
    if (url.endsWith('gap-sweep.json')) return new Response(JSON.stringify(sweep))
    return new Response(JSON.stringify({ vehicles: [], impact: { t: 5 }, duration_s: 7 }))
  }))
})
afterEach(() => vi.unstubAllGlobals())

const stepIndex = (g: number) => sweep.steps.findIndex((s) => s.gap_s === g)

describe('RoadHero: the left-turn gap, by the real engine', () => {
  it('opens on the measured case: the headline, the still, the gap and the rule that applies', async () => {
    render(<RoadHero />)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Dashcam footage, quantified')
    expect(screen.getByRole('img', { name: /left turn/i })).toBeInTheDocument()
    const slider = await screen.findByRole('slider', { name: 'Gap to the oncoming car' })
    expect(slider).toHaveAttribute('aria-valuetext', '1.54 seconds, measured. Left-turn rule applies.')
    expect(screen.getByText('1.54 s, measured')).toBeInTheDocument()
    expect(screen.getByText('The left-turn sample, measured with exact calibration clicks. The rule stops applying past 3.4 s.')).toBeInTheDocument()
    expect(screen.getByTestId('rule-limit')).toBeInTheDocument()
    expect(screen.getByText('Driver B is mostly at fault.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Back to the measured case' })).toBeNull()
  })

  it('slid past the rule: says what if, gives the engine’s verdict, and goes back on request', async () => {
    render(<RoadHero />)
    const slider = await screen.findByRole('slider', { name: 'Gap to the oncoming car' })
    fireEvent.change(slider, { target: { value: String(stepIndex(4.0)) } })
    expect(screen.getByText('4.0 s, what if')).toBeInTheDocument()
    expect(slider).toHaveAttribute('aria-valuetext', '4.0 seconds, what if. Left-turn rule does not apply.')
    expect(screen.getByText(/under 3\.44 s\. No other rule applies, so there's no verdict\./)).toBeInTheDocument()
    expect(screen.queryByText(/isn’t strong enough/)).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Back to the measured case' }))
    expect(slider).toHaveAttribute('aria-valuetext', '1.54 seconds, measured. Left-turn rule applies.')
  })

  it('the main button: Analyze a video in the local app', async () => {
    render(<RoadHero />)
    expect(await screen.findByRole('link', { name: 'Analyze a video' })).toHaveAttribute('href', '?page=analyze')
  })
})
