import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Landing } from './Landing'

/** installed: the bundled sample cases the backend lists */
const serve = (installed: string[]) =>
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url) => {
    const u = String(url)
    if (u.endsWith('/samples/index.json'))
      return new Response(JSON.stringify({ samples: [
        { slug: 'red-light', caption: 'B · 50–100 % · Ran a red light (§ 544.007)' },
        { slug: 'lane-change', caption: 'Insufficient evidence', abstain_note: 'Abstains: B already looked inside A’s lane when first seen, so the cut-in couldn’t be established.' },
      ] }), { status: 200 })
    if (u.endsWith('/cases'))
      return new Response(JSON.stringify(installed.map((case_id) => ({ case_id, evidence_sha256: 'a', received_at: '2026-11-21T15:02:11Z', location_type: 'intersection_signal', user_vehicle: 'A', sample: true }))), { status: 200 })
    return new Response('{"detail":"no"}', { status: 404 })
  })

afterEach(() => vi.restoreAllMocks())

vi.mock('./viewer/SampleViewer', () => ({
  SampleViewer: ({ layout, only }: { layout?: string; only?: string }) =>
    <div role="region" aria-label="Sample viewer" data-layout={layout ?? 'landscape'} data-only={only ?? ''}>viewer</div>,
}))

describe('Landing', () => {
  it('hero: the road hero (its own tests cover the gap slider)', () => {
    serve([])
    render(<Landing />)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Dashcam footage, quantified')
  })

  it('the one live viewer is in the Samples section under the hero', () => {
    serve([])
    render(<Landing />)
    const samples = screen.getByRole('region', { name: 'Samples' })
    expect(within(samples).getByRole('region', { name: 'Sample viewer' })).toBeInTheDocument()
    expect(screen.getAllByRole('region', { name: 'Sample viewer' })).toHaveLength(1)
  })

  it('no thesis block, no dashed // 0X section rules, no demo windows that duplicate the viewer', () => {
    serve([])
    render(<Landing />)
    expect(screen.queryByRole('region', { name: 'Thesis' })).toBeNull()
    expect(screen.queryByText(/^\/\/ 0\d/)).toBeNull()
    expect(screen.queryByText('Show me what happened.')).toBeNull()
  })

  it('validation: four stat cards of real numbers, worse cases beside best, each with a blunt footnote', () => {
    serve([])
    render(<Landing />)
    const band = screen.getByRole('region', { name: 'Validation' })
    expect(within(band).getByRole('heading', { level: 2 })).toHaveTextContent('Measured, not guessed.')
    const cards = within(band).getAllByRole('group')
    expect(cards).toHaveLength(4)
    for (const c of cards) expect(c.querySelector('[data-footnote]')?.textContent?.length).toBeGreaterThan(40)
    expect(band).toHaveTextContent('13 %')
    expect(band).toHaveTextContent('20–36 %') // automatic corners beside the true calibration
    expect(band).toHaveTextContent('0.19 %')
    expect(within(band).getByRole('link', { name: /Known limitation/ })).toHaveAttribute('href', expect.stringContaining('README.md#known-limitation'))
    expect(band).toHaveTextContent('1.5 %') // before the rule audit
    expect(band).toHaveTextContent('3,200')
    expect(within(band).getByRole('link', { name: /Full results/ })).toHaveAttribute('href', expect.stringContaining('README.md#'))
  })

  it('sections in order: hero, how it works, validation, what it checks, why, limits and FAQ, closing', () => {
    serve([])
    render(<Landing />)
    const names = screen.getAllByRole('region').map((r) => r.getAttribute('aria-label')).filter((n) => n !== 'Sample viewer')
    expect(names).toEqual(['CrashLens', 'Samples', 'How it works', 'Validation', 'What it checks', 'Why CrashLens', 'Limits and FAQ', 'Next step'])
  })

  it('how it works: inputs, the reconstruction with its rules engine and uncertainty, then the outputs', () => {
    serve([])
    render(<Landing />)
    const how = screen.getByRole('region', { name: 'How it works' })
    expect(how).toHaveAttribute('id', 'how-it-works')
    expect(within(how).getByRole('heading', { level: 2 })).toHaveTextContent('One video in. A cited answer out.')
    for (const t of ['Inputs', 'Reconstruction', 'Rules engine', 'Uncertainty', 'Outputs']) expect(within(how).getByText(t)).toBeInTheDocument()
  })

  it('what it checks: four numbered rules with statutes; each shows a still of its sample and opens it in the viewer', () => {
    serve([])
    render(<Landing />)
    const checks = screen.getByRole('region', { name: 'What it checks' })
    expect(within(checks).getByText('§ 545.152')).toHaveClass('font-mono')
    const rows = within(checks).getAllByRole('button')
    expect(rows).toHaveLength(4)
    const slugs = ['red-light', 'left-turn', 'rear-end', 'lane-change']
    for (const [k, slug] of slugs.entries()) {
      fireEvent.click(rows[k])
      expect(within(checks).getByRole('img', { name: /reconstruction of the rendered/i })).toHaveAttribute('src', `/landing/rules/${slug}.jpg`)
      expect(within(checks).getByRole('link', { name: 'See it in the viewer →' })).toHaveAttribute('href', `?sample=${slug}#samples`)
    }
    expect(checks).not.toHaveTextContent(/no reconstructed sample yet/i)
    expect(within(checks).queryByRole('region', { name: 'Sample viewer' })).toBeNull()
  })

  it('each rule card shows what the code actually concluded on its sample: a verdict, or why it abstained', async () => {
    serve([])
    render(<Landing />)
    const checks = screen.getByRole('region', { name: 'What it checks' })
    expect(await within(checks).findByText('On this sample: B · 50–100 % · Ran a red light (§ 544.007)')).toBeInTheDocument()
    fireEvent.click(within(checks).getAllByRole('button')[3])
    expect(await within(checks).findByText(/^On this sample: Abstains: B already looked inside A’s lane when first seen/)).toBeInTheDocument()
  })

  it('UI copy says center, not centre (a Texas product)', () => {
    serve([])
    const { container } = render(<Landing />)
    expect(container.textContent).not.toMatch(/centre/i)
    expect(container).toHaveTextContent('Unsafe lane change · left of center')
  })

  it('why CrashLens: four numbered cards', () => {
    serve([])
    render(<Landing />)
    const why = screen.getByRole('region', { name: 'Why CrashLens' })
    for (const t of ['Rules you can read', 'Abstains instead of guessing', 'Runs on your machine', 'Every number has a frame'])
      expect(within(why).getByRole('heading', { name: t })).toBeInTheDocument()
  })

  it('limits in one compact row, the FAQ (6), and the closing panel', () => {
    serve([])
    render(<Landing />)
    const lf = screen.getByRole('region', { name: 'Limits and FAQ' })
    expect(lf).toHaveAttribute('id', 'faq')
    const limits = within(lf).getByRole('list', { name: 'Know the limits' })
    for (const l of ['front camera', 'two vehicles', 'Texas', 'calibration', 'not legal advice']) expect(limits).toHaveTextContent(new RegExp(l, 'i'))
    expect(within(lf).getAllByRole('button', { expanded: false })).toHaveLength(6)
    expect(screen.getByRole('region', { name: 'Next step' })).toHaveTextContent('Less guessing. More evidence.')
  })
})
