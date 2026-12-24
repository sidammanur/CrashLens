/** The replay's timeline: a lane line along the whole clip with the small car riding it. Each dash says how both cars'
 * positions were got at that moment: solid where measured, outlined where filled in across a short gap, faint where
 * assumed (the key is under it). A real range input sits on top, so it works by mouse, touch and keyboard. */
import { type Kind } from '../../lib/laneDashes'
import { LaneCar } from '../local/LaneCar'

const DASH = '#C9952F' // the lane paint, bright enough to read on the page

export function LaneScrubber({ t, duration, impactT, dashes, onSeek }: {
  t: number; duration: number; impactT: number; dashes: Kind[]; onSeek: (t: number) => void
}) {
  const n = dashes.length
  const cycle = 100 / Math.max(1, n) // one dash and its gap per cycle: dash 60 %, gap 40 %
  const pos = duration > 0 ? (t / duration) * 100 : 0
  return (
    <div>
      <div className="relative h-11">
        <div className="absolute inset-y-0" style={{ left: 17, right: 17 }}>
          <svg aria-hidden="true" className="absolute inset-x-0 top-1/2 h-1.5 w-full -translate-y-1/2" preserveAspectRatio="none" viewBox="0 0 100 2">
            {dashes.map((k, i) => (
              <rect key={i} x={i * cycle + cycle * 0.2} y={0.25} width={cycle * 0.6} height={1.5} data-kind={k}
                    fill={k === 'interpolated' ? 'none' : DASH} fillOpacity={k === 'assumed' ? 0.3 : 1}
                    stroke={DASH} strokeWidth={k === 'interpolated' ? 1 : 0} vectorEffect="non-scaling-stroke" />
            ))}
          </svg>
          {duration > 0 && (
            <span aria-hidden="true" className="absolute top-1.5 h-8 w-0.5 -translate-x-1/2 bg-bad" style={{ left: `${(impactT / duration) * 100}%` }} title="Impact" />
          )}
        </div>
        <LaneCar pct={pos} />
        <input type="range" min={0} max={duration || 1} step={0.01} value={t} aria-label="Time"
               aria-valuetext={`${t.toFixed(1)} seconds, impact at ${impactT.toFixed(1)} seconds`}
               onChange={(e) => onSeek(Number(e.target.value))}
               className="road-range absolute inset-0 h-11 w-full cursor-pointer opacity-0" />
      </div>
      <p className="flex flex-wrap gap-x-4 text-[13px] text-ink3" data-testid="lane-key">
        <span><span aria-hidden="true" className="mr-1 inline-block h-1 w-3 align-middle" style={{ background: DASH }} />measured</span>
        <span><span aria-hidden="true" className="mr-1 inline-block h-1 w-3 border align-middle" style={{ borderColor: DASH }} />filled in</span>
        <span><span aria-hidden="true" className="mr-1 inline-block h-1 w-3 align-middle opacity-30" style={{ background: DASH }} />assumed</span>
        <span><span aria-hidden="true" className="mr-1 inline-block h-3 w-0.5 align-middle bg-bad" />impact</span>
      </p>
    </div>
  )
}
