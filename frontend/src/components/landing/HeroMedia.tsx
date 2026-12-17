import { useEffect, useRef, useState } from 'react'
import { reducedMotion } from '../../lib/ui'
import { MeasureChip, Pill, Segmented } from '../ui'

/** The hero's media panel: one of CrashLens's synthetic sample clips playing, with readings from CrashLens's own analysis
 * of it on top (backend/scripts/landing_media.py writes them). A reading appears only where it was measured. */

type Slug = 'left-turn' | 'red-light' | 'rear-end'
export const SAMPLES: readonly { id: Slug; label: string; caption: string }[] = [
  { id: 'left-turn', label: 'Left turn', caption: 'An oncoming car turns left across the camera car’s path.' },
  { id: 'red-light', label: 'Red light', caption: 'Cross traffic enters the intersection on red.' },
  { id: 'rear-end', label: 'Rear-end', caption: 'The camera car closes on the car ahead.' },
]

/** "Runs on" facts; "Source on GitHub", not "open source", while the repository has no licence chosen. */
export const RUNS_ON = ['Your computer', 'Local only', 'Videos never uploaded', 'Source on GitHub'] as const

interface Frame { t: number; b: [number, number, number, number] | null; bMph: number | null; aMph: number | null; signal: string | null }
interface Readings { fps: number; impact_t: number; frames: Frame[] }

const mph = (x: number | null) => (x === null ? '–' : `${Math.round(x)} mph`)
const SIGNAL: Record<string, string> = { green: 'GREEN', yellow: 'YELLOW', red: 'RED', green_arrow: 'ARROW', unknown: 'NOT SEEN' }

export function HeroMedia() {
  const [slug, setSlug] = useState<Slug>('left-turn')
  const [data, setData] = useState<Readings | null>(null)
  const [frame, setFrame] = useState<Frame | null>(null)
  const [fading, setFading] = useState(false)
  const video = useRef<HTMLVideoElement>(null)

  useEffect(() => {
    let alive = true
    setData(null)
    fetch(`/landing/samples/${slug}.json`).then((r) => (r.ok ? r.json() : null)).then((d: Readings | null) => {
      if (!alive || !d) return
      setData(d)
      setFrame(d.frames[0] ?? null)
    }).catch(() => undefined)
    return () => { alive = false }
  }, [slug])

  // keep the readings in step with the clip (one analysed frame every 0.1 s)
  useEffect(() => {
    if (!data) return
    let raf = 0
    let last = -1
    const tick = () => {
      const v = video.current
      if (v) {
        const i = Math.min(data.frames.length - 1, Math.max(0, Math.floor(v.currentTime * data.fps)))
        if (i !== last) { last = i; setFrame(data.frames[i]) }
      }
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [data])

  const choose = (s: Slug) => {
    if (s === slug) return
    if (reducedMotion()) { setSlug(s); return }
    setFading(true)
    window.setTimeout(() => { setSlug(s); setFading(false) }, 200)
  }
  const sample = SAMPLES.find((s) => s.id === slug)!
  const autoplay = !reducedMotion()

  return (
    <div id="samples" className="scroll-mt-24">
      <figure className="relative overflow-hidden rounded-2xl bg-graphite">
        <div className={`crossfade relative aspect-[16/10] w-full sm:aspect-[16/8] ${fading ? 'opacity-0' : 'opacity-100'}`}>
          <video key={slug} ref={video} data-testid="hero-video" src={`/landing/samples/${slug}.mp4`} muted loop playsInline
                 autoPlay={autoplay} controls={!autoplay} preload="metadata" aria-label={`Synthetic sample clip: ${sample.label.toLowerCase()}`}
                 className="absolute inset-0 h-full w-full object-cover" />
          {/* the other vehicle's reading, on the vehicle */}
          {frame?.b && (
            <span className="pointer-events-none absolute -translate-x-1/2 -translate-y-full"
                  style={{ left: `${((frame.b[0] + frame.b[2]) / 2) * 100}%`, top: `${frame.b[1] * 100}%` }}>
              <MeasureChip label="B" value={mph(frame.bMph)} tone="B" className="mb-2" />
            </span>
          )}
          <div className="pointer-events-none absolute bottom-16 left-4 flex flex-wrap gap-2 sm:bottom-20 sm:left-6">
            <MeasureChip label="A" value={mph(frame?.aMph ?? null)} tone="A" />
            {frame?.signal && <MeasureChip label="Signal" value={SIGNAL[frame.signal] ?? '–'} />}
            {frame && data && <MeasureChip label="Time" value={`${frame.t.toFixed(1)} s`} />}
          </div>
        </div>
        <div className="absolute left-1/2 top-4 -translate-x-1/2 sm:top-6">
          <Segmented label="Sample scenario" options={SAMPLES} value={slug} onChange={choose} />
        </div>
        <figcaption className="absolute inset-x-0 bottom-0 flex flex-wrap items-end justify-between gap-3 bg-gradient-to-t from-graphite/90 to-transparent px-4 pb-4 pt-12 sm:px-6 sm:pb-6">
          <span>
            <span className="eyebrow block text-graphite-muted">Synthetic sample · {sample.label}</span>
            <span className="mt-1 block font-serif text-xl text-white sm:text-2xl">{sample.caption}</span>
          </span>
          <span aria-hidden="true" className="hidden gap-2 font-mono text-xs uppercase tracking-wider text-white/80 sm:flex">
            {['Vehicle', 'Signal', 'Lane', 'Time'].map((t) => <span key={t} className="rounded-full border border-white/25 px-3 py-1">{t}</span>)}
          </span>
        </figcaption>
      </figure>
      <p className="mt-3 text-sm text-slate-500">
        Readings are CrashLens&apos;s own analysis of this rendered clip; “–” where nothing was measured at that moment.
      </p>
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <span className="eyebrow mr-2">Runs on</span>
        {RUNS_ON.map((f) => <Pill key={f}>{f}</Pill>)}
      </div>
    </div>
  )
}
