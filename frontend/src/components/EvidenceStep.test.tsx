import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { EvidenceStep } from './EvidenceStep'

vi.mock('./evidence/EvidencePanel', () => ({ EvidencePanel: () => <div>evidence panel</div> }))

const running = { stage: 'reconstructing', percent: 40, message: 'Rebuilding the paths', updated_at: '' } as const
const done = { stage: 'done', percent: 100, message: '8 facts measured', updated_at: '' } as const

describe('EvidenceStep (optional, before the first verdict)', () => {
  it('says the evidence shapes the first verdict, and can be skipped while the analysis runs', () => {
    const onNext = vi.fn()
    render(<EvidenceStep caseId="c1" status={running} onNext={onNext} />)
    expect(screen.getByRole('heading', { name: /Add evidence/ })).toBeInTheDocument()
    expect(screen.getByText(/part of the first verdict/)).toBeInTheDocument()
    expect(screen.getByText('evidence panel')).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Rebuilding the paths')
    fireEvent.click(screen.getByRole('button', { name: 'Skip this step' }))
    expect(onNext).toHaveBeenCalled()
  })

  it('once the analysis is done, offers the results', () => {
    const onNext = vi.fn()
    render(<EvidenceStep caseId="c1" status={done} onNext={onNext} />)
    fireEvent.click(screen.getByRole('button', { name: 'See the results' }))
    expect(onNext).toHaveBeenCalled()
  })
})
