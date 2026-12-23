import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { CaseHeader } from './CaseHeader'

const meta = (case_id: string) => ({ case_id, location_type: 'intersection_signal', user_vehicle: 'A', sample: true,
  evidence_sha256: 'x', received_at: '2026-12-23T00:00:00Z' }) as never

describe('CaseHeader', () => {
  it('labels the hand-written demo as a made-up example', () => {
    render(<CaseHeader meta={meta('demo-left-turn')} />)
    expect(screen.getByRole('note')).toHaveTextContent('Made-up example')
  })
  it('says nothing of the kind on a case measured from video', () => {
    render(<CaseHeader meta={meta('sample-red-light')} />)
    expect(screen.queryByText(/Made-up example/)).toBeNull()
  })
})
