import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { asset, STATIC } from '../../lib/asset'
import { rememberCase } from '../../lib/route' // a case opened from a link here is a real visit, not a stale address
import { inferredSignals, onSite, sampleOutcome, type SampleIndexEntry, cornersNote, errorNote, redLightsNote } from '../../lib/sampleOutcome'
import { openingFrame, type TruthOverlay } from '../../lib/viewer'
import { createReplayStore, ReplayContext } from '../../store'
import type { Scene, Verdict } from '../../types'

// the viewer (and three.js with it) loads only when the samples block nears the screen
const CaseReplay = lazy(() => import('../viewer/CaseReplay').then((m) => ({ default: m.CaseReplay })))

interface Entry { slug: string; title: string; kind: string; abstain_note?: string }

/** Landing block 2 (and the Samples page, `asPage`): the viewer once, Compare first, with one row of sample names above it
 * and one line under it. Rendered samples carry their truth, drawn from Options. */
export function RoadSamples({ asPage = false }: { asPage?: boolean } = {}) {
  const [list, setList] = useState<Entry[]>([])
  const [slug, setSlug] = useState<string | null>(null)
  const [data, setData] = useState<{ slug: string; scene: Scene; verdict: Verdict; truth: TruthOverlay | null } | null>(null)
  const [store] = useState(createReplayStore)
  const box = useRef<HTMLDivElement>(null)
  const [near, setNear] = useState(typeof IntersectionObserver === 'undefined') // mount the viewer when it nears the screen
  useEffect(() => {
    if (near || !box.current) return
    const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) setNear(true) }, { rootMargin: '400px' })
    io.observe(box.current)
    return () => io.disconnect()
  }, [near])
  useEffect(() => {
    let alive = true
    fetch(asset('/samples/index.json')).then((r) => r.json()).then((d: { samples: Entry[] }) => {
      if (!alive || !Array.isArray(d?.samples)) return
      const shown = d.samples.filter((s) => onSite(s as SampleIndexEntry)) // B more than 1 m off: not on the site
      const real = shown.filter((s) => s.kind !== 'synthetic'), synth = shown.filter((s) => s.kind === 'synthetic')
      const all = [...real, ...synth] // real clips first, when any are cleared to publish
      setList(all)
      const want = new URLSearchParams(window.location.search).get('sample')
      setSlug(all.find((s) => s.slug === want)?.slug ?? all[0]?.slug ?? null)
    }).catch(() => undefined)
    return () => { alive = false }
  }, [])
  useEffect(() => {
    if (!slug) return
    let alive = true
    const synthetic = list.find((s) => s.slug === slug)?.kind === 'synthetic'
    Promise.all([fetch(asset(`/samples/${slug}/scene.json`)).then((r) => r.json()), fetch(asset(`/samples/${slug}/verdict.json`)).then((r) => r.json()),
                 synthetic ? fetch(asset(`/samples/${slug}/truth.json`)).then((r) => (r.ok ? r.json() : null)).catch(() => null) : Promise.resolve(null)])
      .then(([scene, verdict, truth]: [Scene, Verdict, TruthOverlay | null]) => {
        if (!alive) return
        store.getState().setDuration(scene.duration_s)
        store.getState().jumpTo(openingFrame(scene))
        setData({ slug, scene, verdict, truth: truth && Array.isArray(truth.paths?.B) ? truth : null })
      }).catch(() => undefined)
    return () => { alive = false }
  }, [slug, store, list])
  const entry = list.find((s) => s.slug === data?.slug)
  return (
    <section aria-label="Samples" id="samples" className={`scroll-mt-20 bg-page font-sans text-ink ${asPage ? 'pb-16 pt-12' : 'py-16 lg:py-20'}`}>
      <div className="mx-auto max-w-[1200px] px-4 lg:px-8">
        {asPage ? <h1 className="font-serif text-[56px] font-[350] leading-none tracking-[-0.03em]">Samples</h1> : <h2 className="t-title">Samples</h2>}
        <div role="radiogroup" aria-label="Sample" className="mt-4 flex flex-wrap gap-2">
          {list.map((s) => (
            <button key={s.slug} type="button" role="radio" aria-checked={slug === s.slug} onClick={() => { setSlug(s.slug); const q = new URLSearchParams(window.location.search); q.set('sample', s.slug); window.history.replaceState(null, '', `?${q}#samples`) }}
                    className={`focus-ring min-h-[44px] rounded border px-4 text-[15px] ${slug === s.slug ? 'border-ink text-ink' : 'border-line2 text-ink2 hover:text-ink'}`}>
              {s.title}
            </button>
          ))}
        </div>
        <div ref={box} className="mt-4">
          {data && near ? (
            <ReplayContext.Provider value={store}>
              <Suspense fallback={<img src={asset(`/samples/${data.slug}/poster.jpg`)} alt="" className="aspect-video w-full rounded bg-panel object-cover" />}>
                <CaseReplay key={data.slug} scene={data.scene} footageUrl={asset(`/samples/${data.slug}/footage.mp4`)} lightsNote={entry?.kind === 'synthetic' ? redLightsNote(data.scene) : null}
                            inferred={inferredSignals(data.scene, data.verdict.facts ?? [])} truth={data.truth} />
              </Suspense>
            </ReplayContext.Provider>
          ) : (
            <img src={asset(`/samples/${slug ?? 'red-light'}/poster.jpg`)} alt="" loading="lazy" className="aspect-video w-full rounded bg-panel object-cover" />
          )}
        </div>
        {data && entry && (
          <p className="t-body mt-3 text-ink2" data-testid="sample-outcome">
            {sampleOutcome(entry.title, data.verdict, entry.abstain_note)}
            {errorNote(entry as SampleIndexEntry) && <span className="block text-[15px] text-ink2" data-testid="error-note">{errorNote(entry as SampleIndexEntry)}.</span>}
            {cornersNote(entry as SampleIndexEntry) && <span className="block text-[14px] text-ink3" data-testid="corners-note">{cornersNote(entry as SampleIndexEntry)}.</span>}
            {!STATIC && <>{' '}<a href={`?case=sample-${data.slug}`} onClick={() => rememberCase(`sample-${data.slug}`)} className="focus-ring text-ink underline underline-offset-4">Open the full result</a></>}
          </p>
        )}
      </div>
    </section>
  )
}
