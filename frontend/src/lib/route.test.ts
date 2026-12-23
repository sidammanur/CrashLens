import { describe, expect, it } from 'vitest'
import { initialCase } from './route'

describe('a fresh visit', () => {
  it('opens a bundled sample (make demo links to one)', () => expect(initialCase('?case=sample-left-turn')).toBe('sample-left-turn'))
  it('never opens a private case it was not opened from', () => expect(initialCase('?case=abc123')).toBeNull())
})
