import { useEffect, useRef, useState } from 'react'
import { traceCells, type TraceScene } from '../../lib/trace'
import { reducedMotion } from '../../lib/ui'

/** The hero's signature visual: the synthetic left-turn sample's two paths, as CrashLens measured them, drawn from above
 * in monospace glyphs on a faint grid. The paths trace in over the clip's own time and the impact cell is marked.
 * Paused off-screen; drawn complete and still under reduced motion. Data: public/landing/samples/left-turn.trace2.json
 * (backend/scripts/landing_media.py --trace; the road comes from the scene's own road spec). */

const GLYPH: Record<string, string> = { measured: '●', interpolated: '○', assumed: '·', unreliable: '×' }
const COLOR = { A: '#2a52be', B: '#b34700', grid: 'rgba(16,24,40,0.16)', impact: '#0b6560', ink: '#3a4356' }
const CELL_W = 12, CELL_H = 20

export function HeroTrace() {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [scene, setScene] = useState<TraceScene | null>(null)
  useEffect(() => {
    let alive = true
    fetch('/landing/samples/left-turn.trace2.json').then((r) => (r.ok ? r.json() : null)).then((d) => alive && d && setScene(d)).catch(() => undefined)
    return () => { alive = false }
  }, [])

  useEffect(() => {
    const c = canvas.current
    if (!c || !scene) return
    const ctx = c.getContext('2d')
    if (!ctx) return
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    const w = c.clientWidth, h = c.clientHeight
    c.width = w * dpr; c.height = h * dpr
    ctx.scale(dpr, dpr)
    const cols = Math.floor(w / CELL_W), rows = Math.floor(h / CELL_H)
    // the last 3 s before the impact: where the turn happens (the full clip is 140 m of straight road)
    const t0 = Math.max(0, scene.impact.t - 3)
    const g = traceCells({ ...scene, vehicles: scene.vehicles.map((v) => ({ ...v, track: v.track.filter((p) => p.t >= t0) })) }, cols, rows)
    const at = (col: number, row: number) => [col * CELL_W + CELL_W / 2, row * CELL_H + CELL_H / 2] as const
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    const draw = (t: number) => {
      ctx.clearRect(0, 0, w, h)
      ctx.font = '13px "IBM Plex Mono", monospace'
      ctx.fillStyle = COLOR.grid
      for (let r = 0; r < rows; r += 2) for (let col = 0; col < cols; col += 2) ctx.fillText('·', ...at(col, r))
      // the road, from the scene's own road spec: carriageway edges, and the crossing road at an intersection
      if (scene.road) {
        const half = scene.road.lanes_per_dir * scene.road.lane_width_m
        const cross = scene.road.template.startsWith('intersection')
        ctx.fillStyle = 'rgba(16,24,40,0.28)'
        const inCross = (row: number) => cross && Math.abs(g.toCell(0, half).row - row) + Math.abs(g.toCell(0, -half).row - row) <= Math.abs(g.toCell(0, half).row - g.toCell(0, -half).row)
        for (let r = 0; r < rows; r++) {
          if (inCross(r)) continue
          for (const x of [-half, half]) { const c = g.toCell(x, 0).col; if (c >= 0 && c < cols) ctx.fillText('│', ...at(c, r)) }
        }
        if (cross) {
          const inside = (col: number) => col > g.toCell(-half, 0).col && col < g.toCell(half, 0).col
          for (let col = 0; col < cols; col++) {
            if (inside(col)) continue
            for (const y of [-half, half]) { const r = g.toCell(0, y).row; if (r >= 0 && r < rows) ctx.fillText('─', ...at(col, r)) }
          }
        }
        ctx.fillStyle = COLOR.grid
      }
      for (const cell of g.cells) {
        if (cell.t > t) continue
        ctx.fillStyle = COLOR[cell.who]
        ctx.fillText(GLYPH[cell.kind] ?? '●', ...at(cell.col, cell.row))
      }
      // each vehicle's letter at the head of its drawn path
      for (const who of ['A', 'B'] as const) {
        const drawn = g.cells.filter((c) => c.who === who && c.t <= t)
        const head = drawn[drawn.length - 1]
        if (!head) continue
        ctx.font = '600 13px "IBM Plex Mono", monospace'
        ctx.fillStyle = COLOR[who]
        const [x, y] = at(head.col, head.row)
        ctx.fillText(who, x + 14, y - 10)
      }
      if (t >= g.impact.t) {
        const [x, y] = at(g.impact.col, g.impact.row)
        ctx.strokeStyle = COLOR.impact; ctx.lineWidth = 1.5
        ctx.strokeRect(x - 11, y - 11, 22, 22)
        ctx.font = '11px "IBM Plex Mono", monospace'
        ctx.fillStyle = COLOR.impact; ctx.textAlign = 'left'
        ctx.fillText(`IMPACT · t=${g.impact.t.toFixed(1)} s`, x + 18, y + 2)
        ctx.textAlign = 'center'
      }
    }
    const end = g.impact.t + 0.3
    if (reducedMotion() || typeof IntersectionObserver === 'undefined') { draw(end); return }
    let raf = 0, start = 0, visible = true
    const loop = (now: number) => {
      if (!start) start = now
      const t = t0 + (((now - start) / 1000) % (end - t0 + 2.5)) // trace in at real speed, hold, repeat
      draw(Math.min(t, end))
      if (visible) raf = requestAnimationFrame(loop)
    }
    const io = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting
      if (visible) { start = 0; raf = requestAnimationFrame(loop) } else cancelAnimationFrame(raf)
    })
    io.observe(c)
    return () => { io.disconnect(); cancelAnimationFrame(raf) }
  }, [scene])

  return (
    <figure className="relative">
      <canvas ref={canvas} role="img" aria-label="Top-down trace of the synthetic left-turn sample: both vehicles' measured paths and the impact point"
              className="h-[360px] w-full lg:h-[460px]" />
      <figcaption className="mt-2 flex flex-wrap gap-x-4 gap-y-1 font-mono text-xs uppercase tracking-[0.12em] text-slate-500">
        <span>● measured</span><span>○ filled in</span><span>· assumed</span>
        <span className="text-slate-400">synthetic left-turn sample · last 3 s before impact</span>
      </figcaption>
    </figure>
  )
}
