import { beforeEach, describe, expect, it } from 'vitest'
import { useReplay } from './store'

const st = () => useReplay.getState()

beforeEach(() => {
  st().setDuration(7)
  st().setSpeed(1)
})

describe('replay store', () => {
  it('seek clamps to [0, duration]', () => {
    st().seek(3.5)
    expect(st().t).toBe(3.5)
    st().seek(-1)
    expect(st().t).toBe(0)
    st().seek(99)
    expect(st().t).toBe(7)
  })

  it('advances only while playing, scaled by speed, and stops at the end', () => {
    st().advance(1)
    expect(st().t).toBe(0)
    st().setSpeed(0.5)
    st().play()
    st().advance(2)
    expect(st().t).toBeCloseTo(1)
    st().setSpeed(1)
    st().advance(100)
    expect(st().t).toBe(7)
    expect(st().playing).toBe(false)
  })

  it('play at the end restarts from zero; toggle pauses', () => {
    st().seek(7)
    st().play()
    expect(st().t).toBe(0)
    expect(st().playing).toBe(true)
    st().toggle()
    expect(st().playing).toBe(false)
  })

  it('jumpTo seeks and pauses', () => {
    st().play()
    st().jumpTo(2.4)
    expect(st().t).toBe(2.4)
    expect(st().playing).toBe(false)
  })
})
