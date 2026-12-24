import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useReplay } from '../../store'
import type { Scene } from '../../types'
import { CaseReplay } from './CaseReplay'

vi.mock('../ReplayCanvas', () => ({ ReplayCanvas: () => <div data-testid="replay">replay</div> }))

const SCENE = {
  case_id: 'c1', duration_s: 6.9, clip_offset_s: 3.2, fps: 30, evidence_sha256: 'x',
  road: { template: 'straight_multilane', lanes_per_dir: 2, lane_width_m: 3.66, stop_line_offset_m: 7.5 },
  signals: [], vehicles: [{ id: 'A', type: 'sedan', track: [] }, { id: 'B', type: 'sedan', track: [] }],
  impact: { t: 5, pos: [0, 0], type: 'rear' },
} as unknown as Scene

beforeEach(() => {
  useReplay.setState({ t: 0, duration: 6.9, playing: false, speed: 1, camera: 'top' })
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => undefined)
})
afterEach(() => vi.restoreAllMocks())

describe('CaseReplay (results page: the same frosted control and Compare as the sample viewer)', () => {
  it('with the footage: opens side by side, the 3D from above; Compare (from A’s seat) stays one choice away', async () => {
    render(<CaseReplay scene={SCENE} footageUrl="/api/cases/c1/video" />)
    const modes = screen.getByRole('radiogroup', { name: 'View' })
    expect(within(modes).getAllByRole('radio').map((r) => r.textContent)).toEqual(['Side by side', 'Footage', 'Reconstruction', 'Compare'])
    expect(within(modes).getByRole('radio', { name: 'Side by side' })).toBeChecked()
    expect(screen.getByRole('group', { name: 'Reconstruction, from above' })).toBeInTheDocument()
    expect(useReplay.getState().camera).toBe('top')
    fireEvent.click(within(modes).getByRole('radio', { name: 'Compare' }))
    expect(screen.getByRole('slider', { name: /Split/ })).toBeInTheDocument()
    expect(useReplay.getState().camera).toBe('driverA')
  })

  it('footage that arrives after the scene opens side by side, unless a view was already picked', () => {
    const { rerender } = render(<CaseReplay scene={SCENE} footageUrl={null} />)
    expect(screen.queryByRole('group', { name: 'Reconstruction, from above' })).toBeNull()
    rerender(<CaseReplay scene={SCENE} footageUrl="/api/cases/c1/video" />)
    expect(screen.getByRole('group', { name: 'Reconstruction, from above' })).toBeInTheDocument()
    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'View' })).getByRole('radio', { name: 'Compare' }))
    rerender(<CaseReplay scene={SCENE} footageUrl="/api/cases/c1/video?v=2" />) // a new URL never overrides the choice
    expect(within(screen.getByRole('radiogroup', { name: 'View' })).getByRole('radio', { name: 'Compare' })).toBeChecked()
  })

  it('Reconstruction keeps the camera choice', async () => {
    render(<CaseReplay scene={SCENE} footageUrl="/api/cases/c1/video" />)
    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'View' })).getByRole('radio', { name: 'Reconstruction' }))
    expect(screen.getByRole('radiogroup', { name: 'Camera' })).toBeInTheDocument()
    expect(await screen.findByTestId('replay')).toBeInTheDocument()
  })

  it('at most six controls show at once (the rest in one Options menu); the Compare divider belongs to the frame', () => {
    const { container } = render(<CaseReplay scene={SCENE} footageUrl="/api/cases/c1/video" />)
    const visible = [...container.querySelectorAll('button, input, [role=slider], [role=radio], summary')]
      .filter((el) => !el.closest('details[data-options] > :not(summary)') && el.getAttribute('aria-label') !== 'Split between the footage and the reconstruction')
    expect(visible.length).toBeLessThanOrEqual(6)
    expect(screen.getByRole('slider', { name: 'Time' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument()
    expect(screen.getByText('Options')).toBeInTheDocument()
  })

  it('without footage (a bundled results-only sample): only the reconstruction, no mode control', async () => {
    render(<CaseReplay scene={SCENE} footageUrl={null} />)
    expect(screen.queryByRole('radiogroup', { name: 'View' })).toBeNull()
    expect(screen.getByRole('radiogroup', { name: 'Camera' })).toBeInTheDocument()
    expect(await screen.findByTestId('replay')).toBeInTheDocument()
  })
})
