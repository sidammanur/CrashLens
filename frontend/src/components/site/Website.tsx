import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { asset } from '../../lib/asset'
import { onSite as onSiteEntry, type SampleIndexEntry } from '../../lib/sampleOutcome'
import { reducedMotion } from '../../lib/ui'
import { usePageMeta } from '../../lib/pageMeta'
import { WebsiteView } from './WebsiteView'
import { FT, laneRuler, landingValues, type LandingData, type LandingState, type Sweep } from '../../lib/landing'
import './website.css'

/** The public landing page, as drawn in docs/redesign/kit/mockup/website.html, on real data. No three.js here. */
export function Website() {
  usePageMeta('CrashLens', 'Dashcam footage, quantified: how far apart the cars were, how fast they were going, and who had to yield.')
  const [data, setData] = useState<LandingData | null>(null)
  const [sweep, setSweep] = useState<Sweep | null>(null)
  const [onSite, setOnSite] = useState(0)
  const [st, setSt] = useState<LandingState>({ gap: 1.54, t: null, hit: 0, ruler: 64, clip: 4.2 })
  const raf = useRef(0)
  const wait = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  useEffect(() => {
    let alive = true
    Promise.all([fetch(asset('/landing/data.json')).then((r) => r.json()), fetch(asset('/landing/hero/gap-sweep.json')).then((r) => r.json()),
                 fetch(asset('/samples/index.json')).then((r) => r.json()).catch(() => ({ samples: [] }))])
      .then(([d, s, idx]: [LandingData, Sweep, { samples: { kind: string; error?: { b_rel_m: number } | null }[] }]) => {
        if (!alive || !Array.isArray(d?.paths) || !Array.isArray(s?.steps)) return
        setData(d); setSweep(s); setSt((x) => ({ ...x, gap: s.measured_gap_s }))
        setOnSite((idx.samples ?? []).filter((x) => onSiteEntry(x as SampleIndexEntry)).length)
      }).catch(() => undefined)
    return () => { alive = false }
  }, [])
  const stop = () => { clearTimeout(wait.current); cancelAnimationFrame(raf.current) }
  useEffect(() => { // the scroll rail's car: CSS moves it where scroll-driven animations exist; elsewhere, this does
    if (typeof CSS !== 'undefined' && CSS.supports?.('animation-timeline: scroll()')) return
    const move = () => {
      const car = document.querySelector<SVGElement>('.site .rcar')
      const max = document.documentElement.scrollHeight - innerHeight
      if (car) car.style.top = `${0.5 + 98 * (max > 0 ? scrollY / max : 0)}%`
    }
    addEventListener('scroll', move, { passive: true })
    move()
    return () => removeEventListener('scroll', move)
  }, [data])
  const play = useCallback(() => {
    stop()
    if (!sweep) return
    if (reducedMotion()) { setSt((x) => ({ ...x, t: null, hit: 0, gap: sweep.measured_gap_s })); return }
    const t0 = performance.now()
    const tick = (now: number) => {
      const s = (now - t0) / 1000
      if (s < 4) setSt((x) => ({ ...x, t: 1 + s, hit: 0 }))
      else if (s < 5.1) setSt((x) => ({ ...x, t: 5, hit: s - 4 }))
      else { setSt((x) => ({ ...x, t: null, hit: 0, gap: sweep.measured_gap_s })); return }
      raf.current = requestAnimationFrame(tick)
    }
    raf.current = requestAnimationFrame(tick)
  }, [sweep])
  useEffect(() => { // both cars drive their measured paths once on load (never with reduced motion)
    if (!data || !sweep || reducedMotion()) return
    wait.current = setTimeout(play, 1400)
    return stop
  }, [data, sweep, play])
  const v = useMemo(() => {
    if (!data || !sweep) return null
    const lo = sweep.steps[0].gap_s, hiGap = sweep.steps[sweep.steps.length - 1].gap_s
    const R = laneRuler(data.camera)
    return landingValues(data, sweep, st, {
      replay: play,
      move: (e) => {
        stop()
        const g = Math.max(lo, Math.min(hiGap, Number(e.target.value)))
        setSt((x) => ({ ...x, t: null, hit: 0, gap: Math.abs(g - sweep.measured_gap_s) < 0.04 ? sweep.measured_gap_s : g }))
      },
      moveRuler: (e) => setSt((x) => ({ ...x, ruler: Number(e.target.value) })),
      hoverRuler: (e) => {
        const r = e.currentTarget.getBoundingClientRect(), row = ((e.clientY - r.top) / r.height) * 540
        if (row > 272) setSt((x) => ({ ...x, ruler: Math.round(Math.max(6, Math.min(100, R.distAt(row) * FT))) }))
      },
      scrub: (e) => setSt((x) => ({ ...x, clip: Number(e.target.value) })),
    }, onSite)
  }, [data, sweep, st, play, onSite])
  if (!v) return <main className="site min-h-screen bg-page" aria-busy="true" />
  return <main className="site"><WebsiteView v={v} /></main>
}
