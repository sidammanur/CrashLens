import { usePlaybackLoop } from '../lib/usePlaybackLoop'
import { SPEEDS, useReplay } from '../store'
import type { Signal } from '../types'
import { STATE_COLOR } from '../lib/signals'

/** A's light over the whole clip, as coloured segments under the scrubber. */
function SignalStrip({ signal, duration }: { signal: Signal; duration: number }) {
  if (duration <= 0) return null
  const segs = signal.states.map((p, i) => {
    const end = signal.states[i + 1]?.t ?? duration
    return { s: p.s, left: (Math.max(0, p.t) / duration) * 100, width: (Math.max(0, Math.min(duration, end) - p.t) / duration) * 100 }
  })
  return (
    <div aria-label={`${signal.faces}'s light over time`} className="absolute -top-2.5 left-0 right-0 h-1.5 overflow-hidden rounded-sm bg-slate-800">
      {segs.map((g) => (
        <span key={`${g.left}-${g.s}`} title={`${signal.faces}'s light: ${g.s}`} className="absolute top-0 h-full"
              style={{ left: `${g.left}%`, width: `${g.width}%`, background: STATE_COLOR[g.s], opacity: g.s === 'unknown' ? 0.35 : 0.9 }} />
      ))}
    </div>
  )
}

export function Timeline({ impactT, signal }: { impactT: number; signal?: Signal }) {
  usePlaybackLoop()
  const { t, duration, playing, speed } = useReplay()
  const toggle = useReplay((s) => s.toggle)
  const seek = useReplay((s) => s.seek)
  const setSpeed = useReplay((s) => s.setSpeed)
  const impactPct = duration > 0 ? (impactT / duration) * 100 : 0

  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-8 rounded-lg border border-slate-800 bg-slate-900 px-4 pb-8 pt-4 sm:flex-nowrap sm:py-4">
      <button
        onClick={toggle}
        aria-label={playing ? 'Pause' : 'Play'}
        className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-slate-100 text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400"
      >
        {playing ? (
          <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
            <rect x="2" y="1" width="3.5" height="12" fill="currentColor" />
            <rect x="8.5" y="1" width="3.5" height="12" fill="currentColor" />
          </svg>
        ) : (
          <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
            <path d="M3 1 L13 7 L3 13 Z" fill="currentColor" />
          </svg>
        )}
      </button>

      <div className="relative order-last min-w-0 basis-full sm:order-none sm:basis-0 sm:flex-1">
        {signal && <SignalStrip signal={signal} duration={duration} />}
        <input
          type="range"
          aria-label="Replay time"
          min={0}
          max={duration}
          step={0.05}
          value={t}
          onChange={(e) => seek(Number(e.target.value))}
          className="relative z-10 h-2 w-full cursor-pointer accent-slate-100"
        />
        <div
          data-testid="impact-tick"
          title={`Impact at ${impactT.toFixed(1)} s`}
          className="pointer-events-none absolute -bottom-4 flex -translate-x-1/2 flex-col items-center"
          style={{ left: `${impactPct}%` }}
        >
          <span className="h-2 w-0.5 bg-amber-400" />
          <span className="text-xs uppercase tracking-wide text-amber-400">impact</span>
        </div>
      </div>

      <output aria-label="Current time" className="w-24 shrink-0 text-right font-mono text-sm tabular-nums">
        t = {t.toFixed(2)} s
      </output>

      <div role="radiogroup" aria-label="Playback speed" className="flex overflow-hidden rounded-md border border-slate-700 text-xs">
        {SPEEDS.map((s) => (
          <button
            key={s}
            role="radio"
            aria-checked={speed === s}
            onClick={() => setSpeed(s)}
            className={`px-3 py-2 font-mono focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400 ${
              speed === s ? 'bg-slate-100 text-slate-900' : 'text-slate-300 hover:bg-slate-800'
            }`}
          >
            {s}×
          </button>
        ))}
      </div>
    </div>
  )
}
