import { describe, expect, it } from 'vitest'
import { traceCells } from './trace'

const scene = {
  impact: { t: 5, pos: [0, 0] as [number, number] },
  vehicles: [
    { id: 'A' as const, track: [{ t: 0, x: 0, y: -40, kind: 'measured' }, { t: 5, x: 0, y: 0, kind: 'measured' }] },
    { id: 'B' as const, track: [{ t: 0, x: 0, y: 40, kind: 'assumed' }, { t: 5, x: 0, y: 1, kind: 'measured' }] },
  ],
}

describe('traceCells (the hero trajectory, from a real scene)', () => {
  it('maps both paths onto a character grid, measured denser than assumed, with the impact cell', () => {
    const g = traceCells(scene, 40, 30)
    expect(g.impact.col).toBeGreaterThanOrEqual(0)
    expect(g.impact.row).toBeGreaterThanOrEqual(0)
    const a = g.cells.filter((c) => c.who === 'A'), b = g.cells.filter((c) => c.who === 'B')
    expect(a.length).toBeGreaterThan(5)
    expect(a.every((c) => c.kind === 'measured')).toBe(true)
    expect(b.some((c) => c.kind === 'assumed')).toBe(true)
    // every cell has the time it is reached, so the trace can draw in over time
    expect(a.every((c) => c.t >= 0 && c.t <= 5)).toBe(true)
    // it fits the grid
    expect(g.cells.every((c) => c.col >= 0 && c.col < 40 && c.row >= 0 && c.row < 30)).toBe(true)
  })
})

describe('traceCells road', () => {
  it('exposes the same world-to-cell mapping, so the road is drawn where the paths are', () => {
    const g = traceCells(scene, 40, 30)
    expect(g.toCell(scene.impact.pos[0], scene.impact.pos[1])).toEqual({ col: g.impact.col, row: g.impact.row })
  })
})
