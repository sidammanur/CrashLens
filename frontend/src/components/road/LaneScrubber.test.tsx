import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { LaneScrubber } from './LaneScrubber'
import { dashKinds } from '../../lib/laneDashes'

describe('LaneScrubber: the timeline as a dashed center line', () => {
  it('a dash is measured, filled in, or absent (assumed), from the worse of the two cars at that time', () => {
    const a = [{ t: 0, kind: 'measured' }, { t: 1, kind: 'measured' }, { t: 2, kind: 'assumed' }]
    const b = [{ t: 0, kind: 'measured' }, { t: 1, kind: 'interpolated' }, { t: 2, kind: 'measured' }]
    expect(dashKinds([a, b] as never, [0, 1, 2])).toEqual(['measured', 'interpolated', 'assumed'])
  })
  it('is a real slider with a spoken value', () => {
    const onSeek = vi.fn()
    render(<LaneScrubber t={1.2} duration={6} impactT={5} dashes={['measured', 'interpolated', 'assumed']} onSeek={onSeek} />)
    const s = screen.getByRole('slider', { name: 'Time' })
    expect(s).toHaveAttribute('aria-valuetext', '1.2 seconds, impact at 5.0 seconds')
    fireEvent.change(s, { target: { value: '3' } })
    expect(onSeek).toHaveBeenCalledWith(3)
  })
  it('draws a dash for every slot, assumed ones faint rather than missing', () => {
    const { container } = render(<LaneScrubber t={0} duration={6} impactT={5} dashes={['measured', 'interpolated', 'assumed']} onSeek={() => {}} />)
    const r = [...container.querySelectorAll('rect[data-kind]')]
    expect(r.map((x) => x.getAttribute('data-kind'))).toEqual(['measured', 'interpolated', 'assumed'])
    expect(r[2]).toHaveAttribute('fill-opacity', '0.3')
    expect(r[1]).toHaveAttribute('fill', 'none')
    // the key keeps measured / filled in / assumed readable without decoding the dashes
    expect(container.querySelector('[data-testid=lane-key]')).toHaveTextContent(/measured.*filled in.*assumed/)
  })
})
