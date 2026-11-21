import { usePlaybackLoop } from '../lib/usePlaybackLoop'
import { SPEEDS, useReplay } from '../store'

export function Timeline({ impactT }: { impactT: number }) {
  usePlaybackLoop()
  const { t, duration, playing, speed } = useReplay()
  const toggle = useReplay((s) => s.toggle)
  const seek = useReplay((s) => s.seek)
  const setSpeed = useReplay((s) => s.setSpeed)
  const impactPct = duration > 0 ? (impactT / duration) * 100 : 0

  return (
    <div className="flex items-center gap-4 rounded-lg border border-slate-800 bg-slate-900 px-4 py-3">
      <button
        onClick={toggle}
        aria-label={playing ? 'Pause' : 'Play'}
        className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-slate-100 text-slate-900 transition-transform hover:scale-105 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400"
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

      <div className="relative flex-1">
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
          <span className="text-[10px] uppercase tracking-wide text-amber-400">impact</span>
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
            className={`px-2.5 py-1.5 font-mono transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400 ${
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
