import { useRef, type KeyboardEvent } from 'react'
import { focusRing } from '../lib/ui'
import { useReplay } from '../store'
import { CAMERA_MODES } from './cameraModes'

/** The replay's camera choice: a radio group (one tab stop; arrow keys move the choice, wrapping at the ends). */
export function CameraTabs() {
  const camera = useReplay((s) => s.camera)
  const setCamera = useReplay((s) => s.setCamera)
  const refs = useRef<(HTMLButtonElement | null)[]>([])
  const onKey = (e: KeyboardEvent, k: number) => {
    const step = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0
    if (!step) return
    e.preventDefault()
    const next = (k + step + CAMERA_MODES.length) % CAMERA_MODES.length
    setCamera(CAMERA_MODES[next].id)
    refs.current[next]?.focus()
  }
  return (
    <div role="radiogroup" aria-label="Camera" className="flex gap-1 rounded bg-slate-950 p-1 text-xs font-semibold">
      {CAMERA_MODES.map((m, k) => (
        <button
          key={m.id}
          ref={(el) => { refs.current[k] = el }}
          type="button"
          role="radio"
          aria-checked={camera === m.id}
          tabIndex={camera === m.id ? 0 : -1}
          onClick={() => setCamera(m.id)}
          onKeyDown={(e) => onKey(e, k)}
          className={`rounded px-3 py-2 ${focusRing} ${camera === m.id ? 'bg-slate-900 text-slate-100 shadow-hair' : 'text-slate-400 hover:text-slate-100'}`}
        >
          {m.label}
        </button>
      ))}
    </div>
  )
}
