import { useCallback, useRef, type KeyboardEvent, type PointerEvent, type ReactNode } from 'react'
import { clampSplit } from '../../lib/viewer'
import { focusRing } from '../../lib/ui'

/** Compare: the footage underneath, the reconstruction over it clipped at a draggable divider (pointer, or arrow keys;
 * Shift for big steps, Home/End for the ends). Used by the sample viewer and the results page. */
export function SplitFrame({ split, onSplit, left, right }: {
  split: number; onSplit: (pct: number) => void; left: ReactNode; right: ReactNode
}) {
  const frame = useRef<HTMLDivElement | null>(null)
  const dragTo = useCallback((clientX: number) => {
    const r = frame.current?.getBoundingClientRect()
    if (r && r.width > 0) onSplit(clampSplit(((clientX - r.left) / r.width) * 100))
  }, [onSplit])
  const onKey = (e: KeyboardEvent) => {
    const step = e.shiftKey ? 10 : 2
    const to = e.key === 'ArrowLeft' ? split - step : e.key === 'ArrowRight' ? split + step : e.key === 'Home' ? 5 : e.key === 'End' ? 95 : null
    if (to === null) return
    e.preventDefault()
    onSplit(clampSplit(to))
  }
  const onDown = (e: PointerEvent<HTMLDivElement>) => {
    e.currentTarget.setPointerCapture?.(e.pointerId)
    dragTo(e.clientX)
  }
  return (
    <div ref={frame} className="absolute inset-0">
      <div className="absolute inset-0">{left}</div>
      <div className="absolute inset-0" style={{ clipPath: `inset(0 0 0 ${split}%)` }}>{right}</div>
      <div role="slider" tabIndex={0} aria-label="Split between the footage and the reconstruction" aria-orientation="horizontal"
           aria-valuemin={5} aria-valuemax={95} aria-valuenow={Math.round(split)} aria-valuetext={`${Math.round(split)}% footage`}
           onKeyDown={onKey} onPointerDown={onDown} onPointerMove={(e) => { if (e.buttons === 1) dragTo(e.clientX) }}
           className={`absolute inset-y-0 z-10 -ml-4 flex w-8 cursor-ew-resize touch-none items-center justify-center ${focusRing}`}
           style={{ left: `${split}%` }}>
        <span className="h-full w-0.5 bg-white/90 shadow" aria-hidden="true" />
        <span className="absolute flex h-9 w-9 items-center justify-center rounded-full border border-white/70 bg-white/80 text-graphite shadow backdrop-blur" aria-hidden="true">⇆</span>
      </div>
    </div>
  )
}
