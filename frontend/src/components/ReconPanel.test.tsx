import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { ReconReport } from '../types'
import { ReconPanel } from './ReconPanel'

const base: ReconReport = {
  camera_height_m: 1.3, focal_source: 'homography', ego_frames_ok: 40, ego_frames_total: 50, other_cls: 'car',
  other_frames: 30, signal_source: 'none', signals_inferred: [], confidence: 0.6, warnings: [],
} as unknown as ReconReport

describe('ReconPanel overlay check', () => {
  it('shows a near-impact disagreement as flagged even when the whole-clip median agrees', () => {
    render(<ReconPanel report={{ ...base, overlay_check: {
      overlay_mph_median: 35, reconstructed_mph_median: 39.7, readings: 8, disagreement: 0.133, flagged: true,
      max_disagreement: 0.15,
      near_impact: { overlay_mph_median: 35, reconstructed_mph_median: 41, readings: 4, disagreement: 0.171 },
    } }} />)
    const row = screen.getByTestId('overlay-check')
    expect(row).toHaveTextContent('last 2 s before impact: 41 vs 35 mph (17 %)')
    expect(row).toHaveTextContent('over 15 %: flagged')
  })
  it('says when the overlay could not be compared because the own speed was mostly assumed', () => {
    render(<ReconPanel report={{ ...base, overlay_check: {
      compared: false, flagged: false, readings: 2,
      reason: 'the own speed was measured at only 2 of 9 overlay readings (3 needed)',
    } as unknown as ReconReport['overlay_check'] }} />)
    expect(screen.getByTestId('overlay-check')).toHaveTextContent('not compared: the own speed was measured at only 2 of 9')
  })
})
