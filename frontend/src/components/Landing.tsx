import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import type { Verdict } from '../types'
import { UploadScreen } from './UploadScreen'

/** The bundled sample case (backend/fixtures/demo-left-turn; served by `make demo` and in the static demo). */
export const SAMPLE_CASE = 'demo-left-turn'

const HOW = [
  { title: 'Upload and confirm the impact', body: 'Drop an .mp4 or .mov. CrashLens finds the moment of impact; you confirm it or pick another.' },
  { title: 'Mark your lane', body: "Place four corners on your lane's painted lines. That calibrates distances, speeds and positions." },
  { title: 'Review, then dispute', body: 'See the replay, the rules that applied and why. Correct any measured fact and the verdict recomputes.' },
]

const pct = (x: number) => `${Math.round(x * 100)}%`

/** The sample case's readout, from its real verdict: shown only when the sample case is available. */
function SamplePreview({ verdict }: { verdict: Verdict }) {
  const top = verdict.fired_rules.find((r) => r.primary) ?? verdict.fired_rules[0]
  const section = top?.statute.match(/§\s*[\d.]+/)?.[0]
  return (
    <figure aria-label="Sample case: left turn" className="overflow-hidden rounded-lg border border-slate-800 bg-slate-900 shadow-hair">
      <img src="/landing/sample-left-turn.jpg" alt="Dashcam frame from the synthetic sample: a red car turning left across the camera car's path"
           width={1280} height={720} className="block aspect-video w-full object-cover" />
      <figcaption className="grid grid-cols-[1fr_auto] items-center gap-4 px-6 py-4">
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-[0.08em] text-slate-500">Sample case · left turn</p>
          {top && (
            <p className="mt-1 text-sm">
              <span>{top.title}</span>
              {section && <span className="font-mono text-slate-400"> · {section}</span>}
            </p>
          )}
          {verdict.split && (
            <div className="mt-3 flex h-3 overflow-hidden rounded-full bg-slate-950" aria-hidden="true">
              <div className="bg-driverA" style={{ width: pct(verdict.split.A) }} />
              <div className="bg-driverB" style={{ width: pct(verdict.split.B) }} />
            </div>
          )}
        </div>
        {verdict.split && (
          <div className="text-right font-mono text-sm">
            <span className="text-driverA">A {pct(verdict.split.A)}</span>
            <span className="text-slate-500"> · </span>
            <span className="text-driverB">B {pct(verdict.split.B)}</span>
            <p className="font-sans text-xs text-slate-500">synthetic sample</p>
          </div>
        )}
      </figcaption>
    </figure>
  )
}

interface Props {
  onUploaded: (id: string) => void
  onOpen: (id: string) => void
  initialFile?: File | null
}

/** The start page: what CrashLens does, its limits, a real sample, the three steps, then the upload form. */
export function Landing({ onUploaded, onOpen, initialFile = null }: Props) {
  const [sample, setSample] = useState<Verdict | null>(null)
  const uploadHeading = useRef<HTMLHeadingElement>(null)
  useEffect(() => {
    let alive = true
    // Only when the sample case is installed (listed): the landing never requests a case that isn't there.
    api.listCases()
      .then((cases) => (cases.some((c) => c.case_id === SAMPLE_CASE) ? api.getVerdict(SAMPLE_CASE) : null))
      .then((v) => { if (alive && v) setSample(v) })
      .catch(() => undefined)
    return () => { alive = false }
  }, [])
  // A file chosen elsewhere (top bar, or dropped on a case page) lands here: go straight to the form.
  useEffect(() => { if (initialFile) uploadHeading.current?.focus() }, [initialFile])

  return (
    <main className="mx-auto max-w-[1200px] px-4 lg:px-8">
      <section className="grid items-center gap-8 py-8 lg:grid-cols-2 lg:gap-12 lg:py-16">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.08em] text-slate-500">Dashcam crash analysis · Texas traffic law</p>
          <h1 className="mt-3 text-[28px] leading-9 lg:text-[40px] lg:leading-[48px]">
            Turn dashcam footage into a measured crash reconstruction, and see which traffic laws apply.
          </h1>
          <p className="mt-4 max-w-xl text-slate-300">
            CrashLens measures both vehicles&apos; speeds, gaps and signal states from your video, rebuilds the crash in 3D,
            and cites the statute behind every point of the fault split. Analysis runs on your own computer: the video
            never leaves it.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <a href="#upload" onClick={(e) => { e.preventDefault(); uploadHeading.current?.scrollIntoView?.({ block: 'start' }); uploadHeading.current?.focus() }}
               className="inline-flex h-12 items-center rounded bg-accent px-6 font-semibold text-white hover:bg-accent-hover focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent">
              Analyze a dashcam video
            </a>
            {sample && (
              <a href={`?case=${SAMPLE_CASE}`}
                 className="inline-flex h-12 items-center rounded border border-slate-700 bg-slate-900 px-6 font-semibold text-slate-100 shadow-hair hover:bg-slate-950 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent">
                Explore a sample case
              </a>
            )}
          </div>
          <p className="mt-6 max-w-xl text-sm text-slate-500">
            Texas statutes only · two vehicles · one forward-facing camera · an evidence summary, not legal advice.
          </p>
        </div>
        {sample && <SamplePreview verdict={sample} />}
      </section>

      <ol aria-label="How it works, in three steps" className="grid gap-4 border-t border-slate-800 py-8 md:grid-cols-3 md:gap-6 lg:py-12">
        {HOW.map((h, k) => (
          <li key={h.title} className="rounded-lg border border-slate-800 bg-slate-900 p-6 shadow-hair">
            <p className="font-mono text-sm text-accent">0{k + 1}</p>
            <h2 className="mt-2 text-lg">{h.title}</h2>
            <p className="mt-2 text-sm text-slate-300">{h.body}</p>
          </li>
        ))}
      </ol>

      <section id="upload" aria-labelledby="upload-heading" className="max-w-3xl scroll-mt-20 pb-12">
        <h2 id="upload-heading" ref={uploadHeading} tabIndex={-1} className="text-2xl focus:outline-none">Analyze a video</h2>
        <p className="mb-6 mt-2 text-sm text-slate-400">
          Three short steps. Only the video is required; the other answers have sensible defaults.
        </p>
        <UploadScreen key={initialFile ? `${initialFile.name}-${initialFile.size}` : 'empty'} initialFile={initialFile}
                      onUploaded={onUploaded} onOpen={onOpen} />
      </section>
    </main>
  )
}
