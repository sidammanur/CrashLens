/** The signature: the timeline drawn as a dashed center line at the real US proportion (10 ft dash, 30 ft gap). A dash
 * is filled where both cars' positions were measured, outlined where one was filled in across a short gap, and left
 * out where one was assumed. A real range input sits on top, so it works by mouse, touch and keyboard. */
import { type Kind } from '../../lib/laneDashes'

export function LaneScrubber({ t, duration, impactT, dashes, onSeek }: {
  t: number; duration: number; impactT: number; dashes: Kind[]; onSeek: (t: number) => void
}) {
  const n = dashes.length
  const cycle = 100 / Math.max(1, n) // one dash and its gap per cycle: dash 25 %, gap 75 % (10 ft : 30 ft)
  const pos = duration > 0 ? (t / duration) * 100 : 0
  return (
    <div className="relative h-8">
      <svg aria-hidden="true" className="absolute inset-x-0 top-1/2 h-2 w-full -translate-y-1/2" preserveAspectRatio="none" viewBox="0 0 100 2">
        {dashes.map((k, i) => k === 'assumed' ? null : (
          <rect key={i} x={i * cycle} y={0.25} width={cycle * 0.25} height={1.5}
                fill={k === 'measured' ? '#F3F4F4' : 'none'} stroke="#F3F4F4" strokeWidth={k === 'measured' ? 0 : 0.3}
                vectorEffect="non-scaling-stroke" />
        ))}
      </svg>
      {duration > 0 && <span aria-hidden="true" className="absolute top-1 h-6 w-px bg-road-page" style={{ left: `${(impactT / duration) * 100}%` }} />}
      <span aria-hidden="true" className="absolute top-0 h-8 w-1 -translate-x-1/2 rounded-road bg-road-yellow" style={{ left: `${pos}%` }} />
      <input type="range" min={0} max={duration || 1} step={0.01} value={t} aria-label="Time"
             aria-valuetext={`${t.toFixed(1)} seconds, impact at ${impactT.toFixed(1)} seconds`}
             onChange={(e) => onSeek(Number(e.target.value))}
             className="road-range absolute inset-0 h-8 w-full cursor-pointer opacity-0" />
    </div>
  )
}
