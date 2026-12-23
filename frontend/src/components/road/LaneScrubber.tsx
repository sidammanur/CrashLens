/** The signature: the timeline drawn as a dashed center line along its whole length. A dash is solid where both cars'
 * positions were measured, outlined where one was filled in across a short gap, and faint where one was assumed. (The
 * real 10 ft : 30 ft proportion left the bar looking empty; Sid dropped it at the Phase 1 review.) A real range input
 * sits on top, so it works by mouse, touch and keyboard. */
import { type Kind } from '../../lib/laneDashes'

export function LaneScrubber({ t, duration, impactT, dashes, onSeek }: {
  t: number; duration: number; impactT: number; dashes: Kind[]; onSeek: (t: number) => void
}) {
  const n = dashes.length
  const cycle = 100 / Math.max(1, n) // one dash and its gap per cycle: dash 60 %, gap 40 %
  const pos = duration > 0 ? (t / duration) * 100 : 0
  return (
    <div className="relative h-8">
      <svg aria-hidden="true" className="absolute inset-x-0 top-1/2 h-2 w-full -translate-y-1/2" preserveAspectRatio="none" viewBox="0 0 100 2">
        {dashes.map((k, i) => (
          <rect key={i} x={i * cycle + cycle * 0.2} y={0.25} width={cycle * 0.6} height={1.5} data-kind={k}
                fill={k === 'interpolated' ? 'none' : '#F3F4F4'} fillOpacity={k === 'assumed' ? 0.22 : 1}
                stroke="#F3F4F4" strokeWidth={k === 'interpolated' ? 1 : 0} vectorEffect="non-scaling-stroke" />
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
