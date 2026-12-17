/** The hero's signature visual: a real sample case's two paths, seen from above, laid onto a character grid. Each cell
 * keeps who passed, how it was known (measured / filled in / assumed) and when, so the trace can draw itself in. */

export interface TraceScene {
  impact: { t: number; pos: [number, number] }
  road?: { template: string; lanes_per_dir: number; lane_width_m: number }
  vehicles: { id: 'A' | 'B'; track: { t: number; x: number; y: number; kind?: string }[] }[]
}
export interface Cell { col: number; row: number; who: 'A' | 'B'; kind: string; t: number }

export function traceCells(scene: TraceScene, cols: number, rows: number) {
  const pts = scene.vehicles.flatMap((v) => v.track.map((p) => [p.x, p.y] as const)).concat([scene.impact.pos])
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1])
  const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2
  // one scale for both axes (no stretching), with a one-cell margin; a cell is about twice as tall as it is wide
  const span = Math.max((Math.max(...xs) - Math.min(...xs)) / (cols - 2), ((Math.max(...ys) - Math.min(...ys)) * 0.5) / (rows - 2), 1e-6)
  const toCell = (x: number, y: number) => ({
    col: Math.round(cols / 2 + (x - cx) / span),
    row: Math.round(rows / 2 - ((y - cy) * 0.5) / span),
  })
  const cells: Cell[] = []
  const seen = new Set<string>()
  for (const v of scene.vehicles) {
    for (let i = 1; i < v.track.length; i++) {
      const a = v.track[i - 1], b = v.track[i]
      const steps = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, (b.y - a.y) * 0.5) / span))
      for (let s = 0; s <= steps; s++) {
        const k = s / steps
        const { col, row } = toCell(a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k)
        const key = `${v.id}:${col}:${row}`
        if (seen.has(key) || col < 0 || col >= cols || row < 0 || row >= rows) continue
        seen.add(key)
        cells.push({ col, row, who: v.id, kind: (k < 0.5 ? a.kind : b.kind) ?? 'measured', t: a.t + (b.t - a.t) * k })
      }
    }
  }
  const imp = toCell(scene.impact.pos[0], scene.impact.pos[1])
  return { cells, toCell, impact: { col: Math.min(cols - 1, Math.max(0, imp.col)), row: Math.min(rows - 1, Math.max(0, imp.row)), t: scene.impact.t } }
}
