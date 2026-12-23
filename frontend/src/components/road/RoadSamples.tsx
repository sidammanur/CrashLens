import { useEffect, useState } from 'react'
import { asset, STATIC } from '../../lib/asset'
import { inferredSignals, sampleOutcome } from '../../lib/sampleOutcome'
import { openingFrame } from '../../lib/viewer'
import { createReplayStore, ReplayContext } from '../../store'
import type { Scene, Verdict } from '../../types'
import { CaseReplay } from '../viewer/CaseReplay'

interface Entry { slug: string; title: string; kind: string; abstain_note?: string }

/** Landing block 2: the viewer once, Compare first, with one row of sample names above it and one line under it. */
export function RoadSamples() {
  const [list, setList] = useState<Entry[]>([])
  const [slug, setSlug] = useState<string | null>(null)
  const [data, setData] = useState<{ slug: string; scene: Scene; verdict: Verdict } | null>(null)
  const [store] = useState(createReplayStore)
  useEffect(() => {
    let alive = true
    fetch(asset('/samples/index.json')).then((r) => r.json()).then((d: { samples: Entry[] }) => {
      if (!alive || !Array.isArray(d?.samples)) return
      const real = d.samples.filter((s) => s.kind !== 'synthetic'), synth = d.samples.filter((s) => s.kind === 'synthetic')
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
    Promise.all([fetch(asset(`/samples/${slug}/scene.json`)).then((r) => r.json()), fetch(asset(`/samples/${slug}/verdict.json`)).then((r) => r.json())])
      .then(([scene, verdict]: [Scene, Verdict]) => {
        if (!alive) return
        store.getState().setDuration(scene.duration_s)
        store.getState().jumpTo(openingFrame(scene))
        setData({ slug, scene, verdict })
      }).catch(() => undefined)
    return () => { alive = false }
  }, [slug, store])
  const entry = list.find((s) => s.slug === data?.slug)
  return (
    <section aria-label="Samples" id="samples" className="scroll-mt-20 bg-road-page py-16 font-road text-road-ink lg:py-20">
      <div className="mx-auto max-w-[1200px] px-4 lg:px-8">
        <h2 className="road-title">Samples</h2>
        <div role="radiogroup" aria-label="Sample" className="mt-4 flex flex-wrap gap-2">
          {list.map((s) => (
            <button key={s.slug} type="button" role="radio" aria-checked={slug === s.slug} onClick={() => { setSlug(s.slug); const q = new URLSearchParams(window.location.search); q.set('sample', s.slug); window.history.replaceState(null, '', `?${q}#samples`) }}
                    className={`road-focus road-label rounded-road border px-3 py-1.5 ${slug === s.slug ? 'border-road-ink bg-road-ink text-road-page' : 'border-road-line text-road-ink2 hover:text-road-ink'}`}>
              {s.title}
            </button>
          ))}
        </div>
        <div className="mt-4">
          {data ? (
            <ReplayContext.Provider value={store}>
              <CaseReplay key={data.slug} scene={data.scene} footageUrl={asset(`/samples/${data.slug}/footage.mp4`)}
                          inferred={inferredSignals(data.scene, data.verdict.facts ?? [])} />
            </ReplayContext.Provider>
          ) : (
            <div className="aspect-video rounded-road bg-road-asphalt" aria-hidden="true" />
          )}
        </div>
        {data && entry && (
          <p className="road-body mt-3 text-road-ink2" data-testid="sample-outcome">
            {sampleOutcome(entry.title, data.verdict, entry.abstain_note)}
            {!STATIC && <>{' '}<a href={`?case=sample-${data.slug}`} className="road-focus text-road-ink underline underline-offset-4">Open the full result</a></>}
          </p>
        )}
      </div>
    </section>
  )
}
