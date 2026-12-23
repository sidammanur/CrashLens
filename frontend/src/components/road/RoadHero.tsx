import { lazy, Suspense, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { asset, home, STATIC } from '../../lib/asset'
import { heroReason } from '../../lib/heroReason'
import { shiftAlong } from '../../lib/shiftAlong'
import { verdictSentence } from '../../lib/verdictSentence'
import type { Scene, Split, SplitRange } from '../../types'
import { EDGE, EDGE_PHONE } from '../../lib/heroLayout'
import type { Insets } from './HeroStage'

const HeroStage = lazy(() => import('./HeroStage'))
const HAS_API = !STATIC
const FT = 3.28084

interface Step {
  gap_s: number; measured: boolean; split: Split | null; split_range: SplitRange | null; confidence: string
  left_turn_rule: string; fired: string[]
}
interface Sweep {
  measured_gap_s: number; measured_distance_m: number; gap_sigma_s: number; fact_t: number
  rule_threshold_s: number; margin_sigma: number; steps: Step[]
}

const nearest = (steps: Step[], g: number) =>
  steps.reduce((best, s, k) => (Math.abs(s.gap_s - g) < Math.abs(steps[best].gap_s - g) ? k : best), 0)

/** Landing block 1: the left-turn sample on one asphalt stage, the headline above the cars and the controls below.
 * The visitor changes the gap to the oncoming car with the slider or by dragging car A. Every step's verdict was
 * computed by the real fault engine (backend/scripts/hero_gap_sweep.py); the page only picks among them. */
export function RoadHero() {
  const [sweep, setSweep] = useState<Sweep | null>(null)
  const [scene, setScene] = useState<Scene | null>(null)
  const [k, setK] = useState<number | null>(null)
  const top = useRef<HTMLDivElement>(null)
  const bottom = useRef<HTMLDivElement>(null)
  const dragFrom = useRef<number | null>(null)
  const [insets, setInsets] = useState<Insets>({ top: 0, bottom: 0, left: 16, right: 16 })
  const [idle, setIdle] = useState(false) // the 3D starts once the page is idle; the still shows until then
  useEffect(() => {
    const w = window as Window & { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number }
    const go = () => setIdle(true)
    if (w.requestIdleCallback) w.requestIdleCallback(go, { timeout: 2500 }); else setTimeout(go, 1200)
  }, [])

  useEffect(() => {
    let alive = true
    fetch(asset('/landing/hero/gap-sweep.json')).then((r) => r.json())
      .then((d: Sweep) => { if (alive && Array.isArray(d?.steps) && d.steps.length) setSweep(d) }).catch(() => undefined)
    fetch(asset('/landing/hero/scene.json')).then((r) => r.json()).then((d: Scene) => alive && setScene(d)).catch(() => undefined)
    return () => { alive = false }
  }, [])

  // On wide screens the stage sits behind both bands; the cars are framed in the space between them.
  useLayoutEffect(() => {
    const measure = () => {
      const wide = window.matchMedia?.('(min-width: 1024px)').matches ?? false
      setInsets(wide
        ? { top: (top.current?.offsetHeight ?? 0) + 8, bottom: (bottom.current?.offsetHeight ?? 0) + 8, left: EDGE, right: EDGE }
        : { top: 56, bottom: 16, left: window.innerWidth >= 768 ? EDGE : EDGE_PHONE, right: window.innerWidth >= 768 ? EDGE : EDGE_PHONE }) // top: room for a label above the far car
    }
    measure()
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(measure) : null
    if (top.current) ro?.observe(top.current)
    if (bottom.current) ro?.observe(bottom.current)
    window.addEventListener('resize', measure)
    return () => { ro?.disconnect(); window.removeEventListener('resize', measure) }
  }, [sweep])

  const measuredK = sweep ? sweep.steps.findIndex((s) => s.measured) : 0
  const i = k ?? measuredK
  const step = sweep?.steps[i] ?? null
  const closing = sweep ? sweep.measured_distance_m / sweep.measured_gap_s : 0 // m/s: measured distance over measured gap
  const shifted = useMemo(() => (scene && sweep && step ? shiftAlong(scene, 'A', (step.gap_s - sweep.measured_gap_s) * closing) : null),
    [scene, sweep, step, closing])
  const applies = step?.left_turn_rule === 'applies'
  const verdict = step ? verdictSentence(step.split, step.split_range, step.confidence) : null
  const reason = step && sweep ? heroReason(step, sweep) : null
  const gapText = step ? (step.measured ? step.gap_s.toFixed(2) : step.gap_s.toFixed(1)) : ''
  const feet = step && sweep ? Math.round((sweep.measured_distance_m + (step.gap_s - sweep.measured_gap_s) * closing) * FT) : 0
  const n = sweep?.steps.length ?? 0
  const stopAt = sweep ? sweep.steps.findIndex((s) => s.left_turn_rule !== 'applies') : -1 // first step past the rule
  const lastOn = stopAt > 0 && sweep ? sweep.steps[stopAt - 1].gap_s : null

  return (
    <section aria-label="CrashLens" className="relative bg-road-asphalt text-road-page lg:h-[760px]">
      <div ref={top} className="relative z-10 mx-auto max-w-[1200px] px-4 pt-10 lg:pointer-events-none lg:px-8 lg:pt-12">
        <h1 className="road-display">Dashcam footage, quantified</h1>
        <p className="road-body mt-3 max-w-2xl text-road-line">
          CrashLens takes a crash video from one dashcam, works out where both cars were and how fast they were going,
          and checks that against Texas traffic law.
        </p>
      </div>

      <div className="relative mt-6 h-[480px] lg:absolute lg:inset-0 lg:mt-0 lg:h-auto">
        <img src={asset('/landing/hero/still.jpg')} fetchPriority="high" alt="Car B makes a left turn across the lane of car A, which is coming the other way"
             className="absolute inset-0 h-full w-full object-cover" />
        {idle && shifted && sweep && (
          <div className="absolute inset-0">
            <Suspense fallback={null}>
              <HeroStage scene={shifted} t={sweep.fact_t} insets={insets} gapText={`${gapText} s, ${feet} ft`}
                         onDrag={(along) => {
                           if (dragFrom.current === null) dragFrom.current = step?.gap_s ?? sweep.measured_gap_s
                           setK(nearest(sweep.steps, dragFrom.current - along / closing)) // forward = closer = shorter gap
                         }}
                         onDragEnd={() => { dragFrom.current = null }} />
            </Suspense>
          </div>
        )}
      </div>

      <div ref={bottom} className="relative z-10 mx-auto max-w-[1200px] px-4 pb-10 pt-6 lg:absolute lg:inset-x-0 lg:bottom-0 lg:px-8 lg:pb-10 lg:pt-0">
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] lg:items-start lg:gap-10">
          {step && verdict && sweep ? (<>
            <div>
              <div className="flex items-baseline justify-between gap-4">
                <label htmlFor="hero-gap" className="road-label">Gap to the oncoming car</label>
                <span className="road-value">{gapText} s, {step.measured ? 'measured' : 'what if'}</span>
              </div>
              <div className="relative mt-2 flex items-center">
                <input id="hero-gap" type="range" min={0} max={n - 1} step={1} value={i}
                       onChange={(e) => setK(Number(e.target.value))}
                       aria-valuetext={`${gapText} seconds, ${step.measured ? 'measured' : 'what if'}. Left-turn rule ${applies ? 'applies' : 'does not apply'}.`}
                       className="road-focus w-full accent-road-yellow" />
                {stopAt > 0 && (
                  <span aria-hidden="true" data-testid="rule-limit"
                        className="pointer-events-none absolute top-1/2 h-4 w-0.5 -translate-x-1/2 -translate-y-1/2 bg-road-page"
                        style={{ left: `calc(8px + (100% - 16px) * ${((stopAt - 0.5) / (n - 1)).toFixed(4)})` }} />
                )}
              </div>
              {lastOn !== null && (
                <p className="road-small mt-4 text-road-line">
                  The left-turn sample, measured with exact calibration clicks. The rule stops applying past {lastOn.toFixed(1)} s.
                </p>
              )}
            </div>
            <div aria-live="polite" className="lg:h-[136px]">
              <p className="road-body">Left-turn rule (§ 545.152) {applies ? 'applies' : 'does not apply'}.</p>
              {reason
                ? <p className="road-small mt-1 text-road-line">{reason}</p>
                : (
                  <p className="road-body text-road-line">
                    {verdict.sentence}{verdict.range && <span className="road-value ml-2 text-road-page">{verdict.range}</span>}
                  </p>
                )}
              {!step.measured && (
                <button type="button" onClick={() => setK(null)} className="road-focus road-small mt-2 underline underline-offset-4">
                  Back to the measured case
                </button>
              )}
            </div>
          </>) : <div className="lg:col-span-2" />}
            <a href={HAS_API ? '?page=analyze' : home('#samples')}
               className="road-focus road-label inline-flex h-11 items-center justify-self-start rounded-road bg-road-yellow px-5 text-road-ink">
              {HAS_API ? 'Analyze a video' : 'Watch a sample'}
            </a>
        </div>
      </div>
    </section>
  )
}
