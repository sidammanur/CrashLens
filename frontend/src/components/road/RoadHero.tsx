import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { asset, home, STATIC } from '../../lib/asset'
import { shiftAlong } from '../../lib/shiftAlong'
import { verdictSentence } from '../../lib/verdictSentence'
import type { Scene, Split, SplitRange } from '../../types'

const HeroStage = lazy(() => import('./HeroStage'))
const HAS_API = !STATIC

interface Step { gap_s: number; measured: boolean; split: Split | null; split_range: SplitRange | null; confidence: string; left_turn_rule: string }
interface Sweep { measured_gap_s: number; measured_distance_m: number; fact_t: number; steps: Step[] }

/** Landing block 1: the left-turn sample, where the visitor changes the gap to the oncoming car. Every step's verdict
 * was computed by the real fault engine (backend/scripts/hero_gap_sweep.py); the slider only picks among them. */
export function RoadHero() {
  const [sweep, setSweep] = useState<Sweep | null>(null)
  const [scene, setScene] = useState<Scene | null>(null)
  const [k, setK] = useState<number | null>(null)
  useEffect(() => {
    let alive = true
    fetch(asset('/landing/hero/gap-sweep.json')).then((r) => r.json())
      .then((d: Sweep) => { if (alive && Array.isArray(d?.steps) && d.steps.length) setSweep(d) }).catch(() => undefined)
    fetch(asset('/landing/hero/scene.json')).then((r) => r.json()).then((d: Scene) => alive && setScene(d)).catch(() => undefined)
    return () => { alive = false }
  }, [])
  const measuredK = sweep ? sweep.steps.findIndex((s) => s.measured) : 0
  const i = k ?? measuredK
  const step = sweep?.steps[i] ?? null
  const shifted = useMemo(() => {
    if (!scene || !sweep || !step) return null
    const closing = sweep.measured_distance_m / sweep.measured_gap_s // m/s: the measured distance over the measured gap
    return shiftAlong(scene, 'A', (step.gap_s - sweep.measured_gap_s) * closing)
  }, [scene, sweep, step])
  const farY = useMemo(() => { // car A's y at the largest gap where the left-turn rule still applies
    if (!scene || !sweep) return 0
    const a = scene.vehicles.find((v) => v.id === 'A')
    const last = [...sweep.steps].reverse().find((s) => s.left_turn_rule === 'applies')
    if (!a || !last) return 0
    const p = a.track.reduce((m, q) => (Math.abs(q.t - sweep.fact_t) < Math.abs(m.t - sweep.fact_t) ? q : m))
    return p.y - (last.gap_s - sweep.measured_gap_s) * (sweep.measured_distance_m / sweep.measured_gap_s) * Math.sin(p.heading)
  }, [scene, sweep])
  const verdict = step ? verdictSentence(step.split, step.split_range, step.confidence) : null
  const applies = step?.left_turn_rule === 'applies'
  const gapText = step ? (step.measured ? step.gap_s.toFixed(2) : step.gap_s.toFixed(1)) : ''

  return (
    <section aria-label="CrashLens" className="relative bg-road-asphalt text-road-page lg:min-h-[600px]">
      <div className="mx-auto max-w-[1200px]">
        <div className="px-4 pt-12 lg:w-[500px] lg:px-8 lg:pt-16">
          <h1 className="road-display">Dashcam footage, quantified</h1>
          <p className="road-body mt-4 max-w-md text-road-line">
            CrashLens takes a crash video from one dashcam, works out where both cars were and how fast they were going,
            and checks that against Texas traffic law.
          </p>
        </div>
        {/* the stage runs from the text column to the right edge of the window */}
        <div className="relative mt-8 h-[320px] lg:absolute lg:mt-0 lg:inset-y-0 lg:right-0 lg:left-[max(520px,calc((100%_-_1200px)/2_+_520px))] lg:h-auto">
          <img src={asset('/landing/hero/still.jpg')} alt="From above: car B makes a left turn across car A's lane"
               className="absolute inset-0 h-full w-full object-cover" />
          {shifted && sweep && (
            <div className="absolute inset-0"><Suspense fallback={null}><HeroStage scene={shifted} t={sweep.fact_t} farY={farY} /></Suspense></div>
          )}
        </div>
        <div className="px-4 pb-12 lg:w-[500px] lg:px-8 lg:pb-16">
          {step && verdict && sweep && (
            <div className="pt-8 max-w-md">
              <div className="flex items-baseline justify-between gap-4">
                <label htmlFor="hero-gap" className="road-label">Gap to the oncoming car</label>
                <span className="road-small text-road-line">{step.measured ? 'Measured' : 'What if'}</span>
              </div>
              <p className="road-value mt-1 text-road-page">{gapText} s</p>
              <input id="hero-gap" type="range" min={0} max={sweep.steps.length - 1} step={1} value={i}
                     onChange={(e) => setK(Number(e.target.value))}
                     aria-valuetext={`${gapText} seconds, ${step.measured ? 'measured' : 'what if'}. Left-turn rule ${applies ? 'applies' : 'does not apply'}.`}
                     className="road-focus mt-2 w-full accent-road-yellow" />
              <p className="road-body mt-4">Left-turn rule (§ 545.152) {applies ? 'applies' : 'does not apply'}.</p>
              <p className="road-body text-road-line">
                {verdict.sentence}{verdict.range && <span className="road-value ml-2 text-road-page">{verdict.range}</span>}
              </p>
              {!step.measured && (
                <button type="button" onClick={() => setK(null)} className="road-focus road-small mt-2 underline underline-offset-4">
                  Back to the measured case
                </button>
              )}
            </div>
          )}
          <a href={HAS_API ? '?page=analyze' : home('#samples')}
             className="road-focus road-label mt-8 inline-flex h-11 items-center rounded-road bg-road-yellow px-5 text-road-ink">
            {HAS_API ? 'Analyze a video' : 'Watch a sample'}
          </a>
        </div>
      </div>
    </section>
  )
}
