import { useEffect, useState, type ReactNode } from 'react'
import { usePageMeta } from '../lib/pageMeta'
import { api } from '../api'
import { REPO_URL } from './SiteFooter'
import { MeasuredRow, ProductWindow, SectionMarker, SystemLink } from './system'
import { ButtonLink, Eyebrow, Reveal } from './ui'
import { DemoReplay } from './landing/DemoReplay'
import { HeroTrace } from './landing/HeroTrace'

/** The bundled sample cases (backend/fixtures/; served by `make demo` and in the static demo). */
export const SAMPLE_CASE = 'demo-left-turn'
const README = `${REPO_URL}/blob/main/README.md`

/** Which bundled samples are installed: the landing never links to (or requests) one that isn't there. */
function useInstalledSamples(): Set<string> {
  const [ids, setIds] = useState<Set<string>>(new Set())
  useEffect(() => {
    let alive = true
    api.listCases().then((cs) => alive && setIds(new Set(cs.filter((c) => c.sample).map((c) => c.case_id)))).catch(() => undefined)
    return () => { alive = false }
  }, [])
  return ids
}

/** A landing section: the numbered mono marker, then its content; generous rhythm (96-128 px). */
function Section({ n, label, id, children, className = '' }: { n: number; label: string; id?: string; children: ReactNode; className?: string }) {
  return (
    <section aria-label={label} id={id} className={`scroll-mt-24 py-24 lg:py-32 ${className}`}>
      <Reveal className="mx-auto max-w-[1200px] px-4 lg:px-8">
        <SectionMarker n={n} label={label} />
        <div className="mt-12">{children}</div>
      </Reveal>
    </section>
  )
}

const THESIS = [
  'After a crash, whoever sets the fault percentage decides who gets paid.',
  'Most drivers have nothing but their word.',
  'A dashcam records what happened; it doesn’t measure it.',
  'CrashLens measures it, and shows its work.',
]

/** Validation rows: every number from docs/resume-numbers.md (rows marked quotable), never rounded in our favour, each
 * with what it is and isn't, and the README section it comes from. */
const VALIDATION = [
  { label: 'Speed · known geometry', value: '13', unit: '% median error', anchor: 'real-world-measurement-accuracy-held-out',
    footnote: 'Your own speed, with the true camera calibration: KITTI-TEST 12.9 %, Argoverse 2 13.0 %. A best case: you won’t have the true calibration.' },
  { label: 'Speed · automatic corners', value: '20–36', unit: '% median error', anchor: 'real-world-measurement-accuracy-held-out',
    footnote: 'With the lane corners placed automatically: KITTI-TEST 20.4 %, Argoverse 2 36.4 % (painted lines, 11 of 25 logs). Calibration is the main error source.' },
  { label: 'Speed · your clicks', value: '16', unit: '% median error', anchor: 'real-world-measurement-accuracy-held-out',
    footnote: 'From clicks on painted lines, simulated from the Argoverse 2 HD map (±3 px): 16.2 %. Real users’ clicks have not been measured yet.' },
  { label: 'Position · 10–20 m', value: '1.75', unit: 'm median error', anchor: 'real-world-measurement-accuracy-held-out',
    footnote: 'Along the road, same simulated clicks. With automatic corners: 2.24 m (Argoverse 2) to 2.91 m (KITTI-TEST).' },
  { label: 'Noise harness', value: '3,200', unit: 'trials per source', anchor: 'fault-layer',
    footnote: '16 rendered crash scenarios × 200, with real measured calibration error injected. Rendered, not real: no public dataset pairs crash video with fault.' },
  { label: 'Wrong driver', value: '0.28', unit: '% of trials', anchor: 'fault-layer',
    footnote: 'Clicked calibration, smooth noise: 9 of 3,200. Automatic corners 1.0 %; harsh stress tests 0.84 % and 1.4 %. Was 1.5 % before the rule audit. Most trials abstain.' },
] as const

export function Landing() {
  const installed = useInstalledSamples()
  const hasSample = installed.has(SAMPLE_CASE)
  usePageMeta('CrashLens', 'Rebuilds a crash in 3D from one dashcam clip, measures speeds and gaps, and shows which Texas traffic laws apply, with every number traced to a frame.')
  useEffect(() => {
    const id = window.location.hash.slice(1)
    if (id) document.getElementById(id)?.scrollIntoView?.({ block: 'start' })
  }, [])

  return (
    <main>
      {/* hero: the claim on the left, our own measured trace on the right, over a faint grid */}
      <section aria-label="CrashLens" className="relative overflow-hidden border-b border-slate-800">
        <div aria-hidden="true" className="hero-grid pointer-events-none absolute inset-0" />
        <div className="relative mx-auto grid max-w-[1200px] items-center gap-12 px-4 py-16 lg:grid-cols-[1.25fr_1fr] lg:px-8 lg:py-24">
          <div>
            <h1 className="display">Dashcam&nbsp;footage, <span className="accent-italic">measured.</span></h1>
            <p className="mt-6 max-w-xl text-lg text-slate-500 lg:text-xl">
              Rebuilds the crash in 3D, measures speeds and gaps, and shows which Texas traffic laws apply, with every
              number traced to a frame.
            </p>
            <p className="mt-6 font-mono text-xs tracking-[0.2em] text-slate-300">DETECT · RECONSTRUCT · EXPLAIN</p>
            <div className="mt-8 flex flex-wrap gap-4">
              <ButtonLink href="?page=analyze" size="lg" arrow>Analyze a video</ButtonLink>
              {hasSample && <SystemLink href={`?case=${SAMPLE_CASE}`}>VIEW A SAMPLE CASE</SystemLink>}
            </div>
          </div>
          <HeroTrace />
        </div>
      </section>

      <Section n={1} label="Thesis">
        <div className="max-w-3xl space-y-4 font-mono text-lg leading-relaxed text-slate-300 lg:text-xl">
          {THESIS.map((line, k) => (
            <p key={line} className={k === THESIS.length - 1 ? 'text-slate-100' : ''}>{line}</p>
          ))}
        </div>
      </Section>

      <Section n={2} label="Demos" id="samples">
        <div className="grid items-center gap-12 lg:grid-cols-[1.4fr_1fr]">
          <ProductWindow request="Show me what happened." title="crashlens · sample case · left turn" backdrop="/landing/renders/left-turn.jpg">
            <DemoReplay caseId={hasSample ? SAMPLE_CASE : null} still="/landing/renders/left-turn.jpg"
                        stillAlt="3D replay of the synthetic left-turn sample: an oncoming car turns across the camera car’s path" />
          </ProductWindow>
          <div>
            <Eyebrow>Replay</Eyebrow>
            <h2 className="mt-4 text-3xl font-medium tracking-[-0.03em] text-slate-100 lg:text-4xl">Both vehicles, rebuilt in 3D from one clip.</h2>
            <p className="mt-4 text-slate-500">
              Paths and speeds measured from the video, labelled measured, filled in or assumed, with the uncertainty drawn around each car.
              It is a reconstruction, not a recording.
            </p>
            {hasSample && <SystemLink href={`?case=${SAMPLE_CASE}`} className="mt-8">OPEN THIS CASE →</SystemLink>}
          </div>
        </div>
      </Section>

      <Section n={3} label="Validation" id="validation" className="bg-paper">
        <div className="border-t border-dashed border-slate-700">
          {VALIDATION.map((v) => (
            <MeasuredRow key={v.label} label={v.label} value={v.value} unit={v.unit} footnote={v.footnote} kind="measured" href={`${README}#${v.anchor}`} />
          ))}
        </div>
        <p className="mt-16 text-center font-serif text-3xl text-slate-100 lg:text-4xl">Every number on this page is measured, never estimated.</p>
        <p className="mt-6 text-center font-mono text-xs uppercase leading-loose tracking-[0.14em] text-slate-500">
          KITTI tracking · test split, 11 sequences · Argoverse 2 · val, 25 logs · 17 rendered crash scenarios · 389 backend tests · 202+ frontend tests
        </p>
      </Section>
    </main>
  )
}
