import { describe, expect, it } from 'vitest'
import { clampView, MIN_H, MIN_W } from './roadView'

describe('clampView', () => {
  it('keeps the crop inside the frame, at least MIN_W x MIN_H, in whole pixels', () => {
    expect(clampView({ x: -10, y: 5.4, w: 50, h: 20 }, 1280, 720)).toEqual({ x: 0, y: 5, w: MIN_W, h: MIN_H })
    expect(clampView({ x: 1200, y: 700, w: 400, h: 300 }, 1280, 720)).toEqual({ x: 880, y: 420, w: 400, h: 300 })
    expect(clampView({ x: 0, y: 0, w: 5000, h: 5000 }, 1280, 720)).toEqual({ x: 0, y: 0, w: 1280, h: 720 })
  })
})
