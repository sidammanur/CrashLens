import { useEffect, useState, type ReactNode } from 'react'
import { usePageMeta } from '../lib/pageMeta'
import { api } from '../api'
import { rememberCase } from '../lib/route'
import { focusRing } from '../lib/ui'
import { REPO_URL } from './SiteFooter'
import { MeasuredRow, ProductWindow, SectionMarker, SystemLink } from './system'
import { Accordion, ButtonLink, DarkPanel, Eyebrow, NumberedRow, Reveal } from './ui'
import { DemoDispute } from './landing/DemoDispute'
import { DemoReplay } from './landing/DemoReplay'
import { DemoRules } from './landing/DemoRules'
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

/** One demo: the product window on one side, a text column on the other (alternating). */
function Demo({ flip = false, eyebrow, title, body, window, link }: {
  flip?: boolean; eyebrow: string; title: string; body: string; window: ReactNode; link?: ReactNode
}) {
  return (
    <div className="grid items-center gap-12 lg:grid-cols-[1.4fr_1fr]">
      <div className={flip ? 'lg:order-2' : ''}>{window}</div>
      <div className={flip ? 'lg:order-1' : ''}>
        <Eyebrow>{eyebrow}</Eyebrow>
        <h2 className="mt-4 text-3xl font-medium tracking-[-0.03em] text-slate-100 lg:text-4xl">{title}</h2>
        <p className="mt-4 text-slate-500">{body}</p>
        {link}
      </div>
    </div>
  )
}

const THESIS = [
  'After a crash, whoever sets the fault percentage decides who gets paid.',
  'Most drivers have nothing but their word.',
  'A dashcam records what happened; it doesn’t measure it.',
  'CrashLens measures it, and shows its work.',
]

/** System facts: what the code is, not measurements. */
const SYSTEM = [
  { label: 'Stages', value: '6', unit: 'from video to verdict', footnote: 'Detect, track, calibrate, measure, smooth, judge. Each stage’s output is kept, so a correction re-runs only what depends on it.', anchor: 'how-it-works' },
  { label: 'Statutes encoded', value: '7', unit: 'Texas statutes', footnote: 'Plus a general duty of care: 8 rules in one readable file (rules.yaml). No rule, no fault: it abstains instead.', anchor: 'what-it-does' },
  { label: 'Uploads', value: '0', unit: 'bytes leave your computer', footnote: 'The analysis runs locally; fonts and 3D models are bundled. The video and your evidence stay on this machine.', anchor: 'run-it' },
] as const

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

const CHECKS = [
  { category: 'Red lights & stop signs', title: 'Ran a red light · failed to stop', statutes: ['§ 544.007', '§ 545.153'], render: 'red-light', sample: 'demo-red-light',
    alt: '3D replay of the synthetic red-light sample: cross traffic enters the intersection on red', caption: 'The light each driver saw, read at the stop line.' },
  { category: 'Left turns', title: 'Failed to yield on a left turn', statutes: ['§ 545.152'], render: 'left-turn', sample: 'demo-left-turn',
    alt: '3D replay of the synthetic left-turn sample: an oncoming car turns across the camera car’s path', caption: 'The turn, and how soon the oncoming car arrived.' },
  { category: 'Following distance', title: 'Followed too closely', statutes: ['§ 545.062'], render: 'rear-end', sample: 'demo-rear-end',
    alt: '3D replay of the synthetic rear-end sample: the camera car closes on the car ahead', caption: 'The gap in seconds, and whether a stop was possible.' },
  { category: 'Lane changes & centre line', title: 'Unsafe lane change · left of centre', statutes: ['§ 545.060', '§ 545.051'], render: 'lane-change', sample: null,
    alt: '3D replay of the synthetic lane-change sample: a car moves across a lane line before impact', caption: 'A move across a lane line, or over the centre line you marked.' },
] as const

function Checks({ installed }: { installed: Set<string> }) {
  const [active, setActive] = useState(0)
  const c = CHECKS[active]
  return (
    <div className="grid items-start gap-8 lg:grid-cols-[1fr_1.15fr] lg:gap-12">
      <div className="border-t border-slate-800">
        {CHECKS.map((x, k) => (
          <NumberedRow key={x.category} index={k + 1} category={x.category} title={x.title} active={k === active} onSelect={() => setActive(k)}
                       line={<span className="flex flex-wrap gap-x-3">{x.statutes.map((s) => <span key={s} className="font-mono">{s}</span>)}</span>} />
        ))}
      </div>
      <figure className="relative overflow-hidden rounded-2xl border border-slate-800 bg-graphite">
        <img src={`/landing/renders/${c.render}.jpg`} alt={c.alt} width={1108} height={960} loading="lazy"
             className="aspect-[4/3] w-full object-cover object-bottom" />
        <figcaption className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-4 bg-gradient-to-t from-graphite/90 to-transparent p-6 pt-16">
          <span>
            <span className="block font-mono text-xs uppercase tracking-[0.14em] text-graphite-muted">{c.category} · 3D replay</span>
            <span className="mt-1 block font-serif text-2xl text-white">{c.caption}</span>
          </span>
          {c.sample && installed.has(c.sample) && (
            <a href={`?case=${c.sample}`} onClick={() => rememberCase(c.sample)} className={`inline-flex h-10 shrink-0 items-center gap-2 rounded-full bg-white px-4 text-sm font-semibold text-slate-100 ${focusRing}`}>
              Explore <span aria-hidden="true">→</span>
            </a>
          )}
        </figcaption>
      </figure>
    </div>
  )
}

const LIMITS = [
  ['Camera', 'One forward-facing camera, in a car that was in the crash. Rear-facing footage and bystander video are refused.'],
  ['Vehicles', 'Two vehicles. A third in or near contact is refused.'],
  ['Law', 'Texas statutes only.'],
  ['Error', 'Calibration is the main error source: about 13 % speed error at best, 20–36 % with automatic corners. A poor calibration mostly abstains.'],
  ['Status', 'An evidence summary: not legal advice, not a substitute for an attorney, not an official fault determination.'],
] as const

const FAQ = [
  { q: 'Is this legal advice?', a: 'No. CrashLens is an engineering project: the fault split is an evidence summary, not legal advice, not a substitute for an attorney and not an official fault determination.' },
  { q: 'Does my video leave my computer?', a: 'No. The analysis runs on your own computer and uploads stay on this machine. The app’s fonts and 3D models are bundled with it, so opening it contacts no outside server.' },
  { q: 'How accurate is it?', a: 'With the true camera calibration, your own speed is about 13 % off (median, KITTI-TEST and Argoverse 2). From your clicks on painted lines, about 16 %, and positions 10–20 m away about 1.75 m. With automatic corners, 20–36 %. Margins follow the calibration, so a poor one mostly abstains. On 3,200 synthetic crashes with real measured error, 0.28 % named the wrong driver with clicked calibration.' },
  { q: 'What crashes does it support?', a: 'Two vehicles, one forward-facing camera, Texas statutes. It checks red lights, stop signs, left turns, following distance, lane changes, the centre line, unsafe speed and failure to avoid. A third vehicle in or near contact, or a rear-facing camera, is refused.' },
  { q: 'What happens when it isn’t sure?', a: 'It abstains. No evidence for a primary violation means “insufficient evidence”, never a 50/50 guess. A split built on weak evidence is labelled low confidence, shown as a range rather than one number, with the reasons.' },
  { q: 'Can I add a police report?', a: 'Yes: a Texas CR-3 crash report, photos, witness statements, a second video or other documents. Evidence fills in what the video can’t see, or is shown as a conflict with both values; it never silently overrides what the video measured.' },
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
              {hasSample && <SystemLink href={`?case=${SAMPLE_CASE}`} onClick={() => rememberCase(SAMPLE_CASE)}>VIEW A SAMPLE CASE</SystemLink>}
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

      <Section n={2} label="System" className="bg-paper">
        <div className="grid items-start gap-12 lg:grid-cols-[1fr_1fr]">
          <ol className="grid gap-3">
            {[
              ['Inputs', 'Dashcam video · four calibration clicks · optional evidence', 'border-dashed bg-white'],
              ['01 · Reconstruction', 'Both vehicles found in every frame, the road calibrated from your clicks, paths and speeds rebuilt in metres', 'border-accent-line bg-gradient-to-br from-white to-accent-soft'],
              ['02 · Rules engine', 'Texas statutes, applied to the measured facts', 'bg-white'],
              ['03 · Uncertainty', 'Every fact carries its error; a close call abstains', 'bg-white'],
              ['Outputs', '3D replay · fault split with statute citations · evidence report · dispute log', 'border-graphite bg-graphite text-graphite-ink'],
            ].map(([t, body, cls], k, all) => (
              <li key={t} className="relative">
                <div className={`rounded-xl border border-slate-800 p-5 ${cls}`}>
                  <p className={`font-mono text-xs uppercase tracking-[0.14em] ${k === all.length - 1 ? 'text-graphite-muted' : 'text-slate-500'}`}>{t}</p>
                  <p className={`mt-1 ${k === all.length - 1 ? 'text-white' : 'text-slate-300'}`}>{body}</p>
                </div>
                {k < all.length - 1 && <span aria-hidden="true" className="connector-pulse ml-8 block h-3 w-px bg-accent" />}
              </li>
            ))}
          </ol>
          <div className="border-t border-dashed border-slate-700">
            {SYSTEM.map((v) => (
              <MeasuredRow key={v.label} label={v.label} value={v.value} unit={v.unit} footnote={v.footnote} kind="design" href={`${README}#${v.anchor}`} />
            ))}
          </div>
        </div>
      </Section>

      <Section n={3} label="Demos" id="samples">
        <div className="space-y-24">
          <Demo eyebrow="Replay" title="Both vehicles, rebuilt in 3D from one clip."
                body="Paths and speeds measured from the video, labelled measured, filled in or assumed, with the uncertainty drawn around each car. It is a reconstruction, not a recording."
                window={(
                  <ProductWindow request="Show me what happened." title="crashlens · sample case · left turn · replay" backdrop="/landing/renders/left-turn.jpg">
                    <DemoReplay caseId={hasSample ? SAMPLE_CASE : null} still="/landing/renders/left-turn.jpg"
                                stillAlt="3D replay of the synthetic left-turn sample: an oncoming car turns across the camera car’s path" />
                  </ProductWindow>
                )}
                link={hasSample && <SystemLink href={`?case=${SAMPLE_CASE}`} onClick={() => rememberCase(SAMPLE_CASE)} className="mt-8">OPEN THIS CASE →</SystemLink>} />
          <Demo flip eyebrow="Rules" title="Every percentage traces to a statute and a measured fact."
                body="The rules that applied, each with its statute and the facts behind it. Every fact jumps to its moment in the video."
                window={(
                  <ProductWindow request="Why is B responsible, and how sure is it?" title="crashlens · sample case · left turn · verdict" backdrop="/landing/renders/left-turn.jpg">
                    <DemoRules caseId={hasSample ? SAMPLE_CASE : null} />
                  </ProductWindow>
                )} />
          <Demo eyebrow="Disputes" title="Disagree with a fact; the verdict recomputes."
                body="Your word alone marks a fact disputed. Stronger evidence, such as a second video, corrects it and the split is worked out again. Nothing the video measured is ever silently overwritten."
                window={(
                  <ProductWindow request="What if the light was yellow?" title="crashlens · sample case · red light · dispute" backdrop="/landing/renders/red-light.jpg">
                    <DemoDispute />
                  </ProductWindow>
                )} />
        </div>
      </Section>

      <Section n={4} label="Validation" id="validation" className="bg-paper">
        <div className="border-t border-dashed border-slate-700">
          {VALIDATION.map((v) => (
            <MeasuredRow key={v.label} label={v.label} value={v.value} unit={v.unit} footnote={v.footnote} kind="measured" href={`${README}#${v.anchor}`} />
          ))}
        </div>
        <p className="mt-16 text-center font-serif text-3xl text-slate-100 lg:text-4xl">Every number on this page is measured, never estimated.</p>
        <p className="mt-6 text-center font-mono text-xs uppercase leading-loose tracking-[0.14em] text-slate-500">
          KITTI tracking · test split, 11 sequences · Argoverse 2 · val, 25 logs · 17 rendered crash scenarios · 393 backend tests · 215+ frontend tests
        </p>
      </Section>

      <Section n={5} label="What it checks">
        <Checks installed={installed} />
      </Section>

      <Section n={6} label="Limits" className="bg-paper">
        <dl className="border border-slate-700">
          {LIMITS.map(([k, v], i) => (
            <div key={k} className={`grid gap-2 p-6 md:grid-cols-[200px_1fr] ${i ? 'border-t border-slate-700' : ''}`}>
              <dt className="font-mono text-xs uppercase tracking-[0.14em] text-slate-500">{k}</dt>
              <dd className="font-mono text-sm text-slate-300">{v}</dd>
            </div>
          ))}
        </dl>
      </Section>

      <Section n={7} label="FAQ">
        <div className="grid gap-12 lg:grid-cols-[1fr_2fr]">
          <h2 className="h-section">Accuracy, privacy, <span className="accent-italic">limits.</span></h2>
          <Accordion items={FAQ} />
        </div>
      </Section>

      <section aria-label="Next step" className="px-4 pb-8 lg:px-8">
        <DarkPanel className="mx-auto max-w-[1200px] px-6 py-20 text-center lg:py-28">
          <p className="font-mono text-xs uppercase tracking-[0.14em] text-graphite-muted">Next step</p>
          <h2 className="display mt-4 text-white">Less guessing. <span className="accent-italic text-accent-bright">More evidence.</span></h2>
          <p className="mt-6 text-lg text-graphite-muted">Bring one dashcam clip.</p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <ButtonLink href="?page=analyze" variant="light" size="lg" arrow>Analyze a video</ButtonLink>
            {hasSample && <ButtonLink href={`?case=${SAMPLE_CASE}`} onClick={() => rememberCase(SAMPLE_CASE)} variant="outlineLight" size="lg" arrow>Explore a sample case</ButtonLink>}
          </div>
        </DarkPanel>
      </section>
    </main>
  )
}
