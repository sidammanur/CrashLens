import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { api } from '../../api'
import { reducedMotion } from '../../lib/ui'
import { useReplay } from '../../store'
import type { Scene } from '../../types'
import { Skeleton } from '../ui'

const ReplayCanvas = lazy(() => import('../ReplayCanvas').then((m) => ({ default: m.ReplayCanvas })))

/** Demo "Show me what happened.": the real 3D replay of a bundled sample case, scrubbing itself up to the impact.
 * Loaded only when it scrolls into view; paused off-screen; still under reduced motion; on small screens (and when the
 * sample isn't installed) our still render stands in. */
export function DemoReplay({ caseId, still, stillAlt }: { caseId: string | null; still: string; stillAlt: string }) {
  const box = useRef<HTMLDivElement>(null)
  const [inView, setInView] = useState(false)
  const [scene, setScene] = useState<Scene | null>(null)
  const small = typeof window !== 'undefined' && window.matchMedia?.('(max-width: 767px)').matches
  const live = !!caseId && !small

  useEffect(() => {
    if (!live || !box.current || typeof IntersectionObserver === 'undefined') return // no observer: the still stays
    const io = new IntersectionObserver(([e]) => setInView(e.isIntersecting), { rootMargin: '200px 0px' })
    io.observe(box.current)
    return () => io.disconnect()
  }, [live])

  useEffect(() => {
    if (!live || !inView || scene || !caseId) return
    let alive = true
    api.getScene(caseId).then((s) => { if (!alive) return; useReplay.getState().setDuration(s.duration_s); useReplay.getState().setCamera('chase'); setScene(s) }).catch(() => undefined)
    return () => { alive = false }
  }, [live, inView, scene, caseId])

  // the scripted playthrough: from 1.5 s before the impact to just after it, then hold, then again
  useEffect(() => {
    if (!scene || !inView) return
    const from = Math.max(0, scene.impact.t - 2.5), to = scene.impact.t + 0.6
    if (reducedMotion()) { useReplay.getState().jumpTo(scene.impact.t - 0.3); return }
    let raf = 0, start = 0
    const tick = (now: number) => {
      if (!start) start = now
      const k = ((now - start) / 1000) % (to - from + 2)
      useReplay.getState().jumpTo(Math.min(to, from + k))
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [scene, inView])

  return (
    <div ref={box} className="bg-white">
      {live && scene ? (
        <Suspense fallback={<Skeleton label="Loading the 3D replay" className="h-[460px]" />}>
          <ReplayCanvas scene={scene} />
        </Suspense>
      ) : (
        <img src={still} alt={stillAlt} width={1108} height={960} loading="lazy" className="aspect-[4/3] w-full object-cover object-bottom" />
      )}
    </div>
  )
}
