import { describe, expect, it } from 'vitest'
import sweep from '../../public/landing/hero/gap-sweep.json'
import { heroReason } from './heroReason'

const at = (g: number) => sweep.steps.find((s) => s.gap_s === g)!

describe('heroReason: the engine’s reason past the left-turn limit', () => {
  it('none while the rule applies', () => expect(heroReason(at(3.4), sweep)).toBeNull())
  it('past it: the rule’s 4.0 s limit less twice the 0.28 s error, and no other rule', () => {
    expect(heroReason(at(4.0), sweep)).toBe(
      "It needs the oncoming car under 4.0 s away, even with the gap's 0.28 s measurement error counted twice: under 3.44 s. "
      + "No other rule applies, so there's no verdict.")
  })
})
