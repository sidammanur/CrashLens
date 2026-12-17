import { act, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useTween } from './useTween'

const reduce = (on: boolean) =>
  vi.stubGlobal('matchMedia', (q: string) => ({ matches: on && q.includes('reduce'), media: q, addEventListener() {}, removeEventListener() {} }))

afterEach(() => vi.unstubAllGlobals())

describe('useTween', () => {
  it('jumps straight to the new value when the user asks for reduced motion', () => {
    reduce(true)
    const { result, rerender } = renderHook(({ v }) => useTween(v), { initialProps: { v: 0.2 } })
    act(() => rerender({ v: 0.9 }))
    expect(result.current).toBe(0.9)
  })

  it('otherwise eases toward it (not there on the first frame)', () => {
    reduce(false)
    const { result, rerender } = renderHook(({ v }) => useTween(v), { initialProps: { v: 0.2 } })
    act(() => rerender({ v: 0.9 }))
    expect(result.current).toBe(0.2)
  })
})
