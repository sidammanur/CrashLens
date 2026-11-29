import { useRef } from 'react'
import type { RoadView } from '../types'

const MIN_W = 160
const MIN_H = 90

interface Props {
  imageSrc: string
  width: number // source pixels
  height: number
  value: RoadView
  onChange: (v: RoadView) => void
}

type Handle = 'move' | 'nw' | 'ne' | 'sw' | 'se'

export function clampView(v: RoadView, width: number, height: number): RoadView {
  const w = Math.round(Math.min(width, Math.max(MIN_W, v.w)))
  const h = Math.round(Math.min(height, Math.max(MIN_H, v.h)))
  const x = Math.round(Math.min(width - w, Math.max(0, v.x)))
  const y = Math.round(Math.min(height - h, Math.max(0, v.y)))
  return { x, y, w, h }
}

/** Drag a rectangle around the road-facing camera's panel of an edited / broadcast video (Section 3). */
export function RoadViewPicker({ imageSrc, width, height, value, onChange }: Props) {
  const svg = useRef<SVGSVGElement | null>(null)
  const drag = useRef<{ handle: Handle; start: [number, number]; orig: RoadView } | null>(null)

  const toSrc = (clientX: number, clientY: number): [number, number] | null => {
    const r = svg.current?.getBoundingClientRect()
    if (!r || r.width === 0 || r.height === 0) return null
    return [((clientX - r.left) / r.width) * width, ((clientY - r.top) / r.height) * height]
  }

  const onMove = (e: React.PointerEvent) => {
    const d = drag.current
    const p = d && toSrc(e.clientX, e.clientY)
    if (!d || !p) return
    const dx = p[0] - d.start[0]
    const dy = p[1] - d.start[1]
    const o = d.orig
    const next: Record<Handle, RoadView> = {
      move: { ...o, x: o.x + dx, y: o.y + dy },
      nw: { x: o.x + dx, y: o.y + dy, w: o.w - dx, h: o.h - dy },
      ne: { x: o.x, y: o.y + dy, w: o.w + dx, h: o.h - dy },
      sw: { x: o.x + dx, y: o.y, w: o.w - dx, h: o.h + dy },
      se: { x: o.x, y: o.y, w: o.w + dx, h: o.h + dy },
    }
    onChange(clampView(next[d.handle], width, height))
  }

  const start = (handle: Handle) => (e: React.PointerEvent) => {
    const p = toSrc(e.clientX, e.clientY)
    if (!p) return
    drag.current = { handle, start: p, orig: value }
    ;(e.target as Element).setPointerCapture?.(e.pointerId)
    e.stopPropagation()
  }

  const { x, y, w, h } = value
  const corners: [Handle, number, number][] = [['nw', x, y], ['ne', x + w, y], ['sw', x, y + h], ['se', x + w, y + h]]
  const field = (k: keyof RoadView, label: string) => (
    <label className="flex items-center gap-1">
      <span className="text-slate-400">{label}</span>
      <input type="number" value={value[k]} aria-label={`Road view ${label}`}
             onChange={(e) => onChange(clampView({ ...value, [k]: Number(e.target.value) }, width, height))}
             className="w-20 rounded border border-slate-700 bg-slate-900 px-1 py-0.5 font-mono" />
    </label>
  )

  return (
    <div className="space-y-2">
      <div className="relative w-full overflow-hidden rounded border border-slate-800 bg-black" style={{ aspectRatio: `${width} / ${height}` }}>
        <img src={imageSrc} alt="First frame of the video" className="absolute inset-0 h-full w-full select-none" draggable={false} />
        <svg ref={svg} viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" className="absolute inset-0 h-full w-full touch-none"
             onPointerMove={onMove} onPointerUp={() => { drag.current = null }} onPointerLeave={() => { drag.current = null }}
             aria-label="Road camera crop">
          <path d={`M0 0H${width}V${height}H0Z M${x} ${y}V${y + h}H${x + w}V${y}Z`} fill="rgba(15,14,12,0.6)" fillRule="evenodd"
                className="pointer-events-none" />
          <rect x={x} y={y} width={w} height={h} fill="transparent" stroke="#fbbf24" strokeWidth={2} vectorEffect="non-scaling-stroke"
                className="cursor-move" onPointerDown={start('move')} data-testid="road-view-rect" />
          {corners.map(([k, cx, cy]) => (
            <circle key={k} cx={cx} cy={cy} r={height / 60} fill="#fbbf24" stroke="#111827" strokeWidth={2}
                    vectorEffect="non-scaling-stroke" className="cursor-nwse-resize" onPointerDown={start(k)} />
          ))}
        </svg>
      </div>
      <div className="flex flex-wrap gap-3 text-sm">{field('x', 'x')}{field('y', 'y')}{field('w', 'width')}{field('h', 'height')}</div>
    </div>
  )
}
