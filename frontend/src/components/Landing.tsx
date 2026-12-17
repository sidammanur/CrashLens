import { useEffect, useState, type ReactNode } from 'react'
import { usePageMeta } from '../lib/pageMeta'
import { api } from '../api'
import { rememberCase } from '../lib/route'
import { focusRing } from '../lib/ui'
import { REPO_URL } from './SiteFooter'
import { Accordion, ButtonLink, DarkPanel, Eyebrow, NumberedRow, Reveal, SectionHeading } from './ui'
import { SampleViewer } from './viewer/SampleViewer'

const README = `${REPO_URL}/blob/main/README.md`
const HAS_API = import.meta.env.VITE_STATIC !== '1'

/** Which bundled samples are installed: the landing never links to (or requests) one that isn't there. */
function useInstalledSamples(): Set<string> {
  const [ids, setIds] = useState<Set<string>>(new Set())
  useEffect(() => {
    if (!HAS_API) return
    let alive = true
    api.listCases().then((cs) => alive && setIds(new Set(cs.filter((c) => c.sample).map((c) => c.case_id)))).catch(() => undefined)
    return () => { alive = false }
  }, [])
  return ids
}

/** The glyph-trace motif as a small divider: ● measured ○ filled in · assumed (the replay's own trail legend). */
function GlyphRule() {
  return (
    <div aria-hidden="true" className="mx-auto flex max-w-[1200px] items-center gap-4 px-4 lg:px-8">
      <span className="h-px flex-1 bg-slate-800" />
      <span className="font-mono text-xs tracking-[0.5em] text-slate-500">● ○ ·</span>
      <span className="h-px flex-1 bg-slate-800" />
    </div>
  )
}

/** A landing section: a small mono eyebrow, then its content; generous rhythm (96-128 px). */
function Section({ label, id, children, className = '' }: { label: string; id?: string; children: ReactNode; className?: string }) {
  return (
    <section aria-label={label} id={id} className={`scroll-mt-24 py-24 lg:py-32 ${className}`}>
      <Reveal className="mx-auto max-w-[1200px] px-4 lg:px-8">
        <Eyebrow>{label}</Eyebrow>
        <div className="mt-8">{children}</div>
      </Reveal>
    </section>
  )
}

const PROMISES = ['Runs on your computer', 'Videos never uploaded', 'Open source', 'Not legal advice'] as const

/** Validation cards: every number from docs/resume-numbers.md (rows marked quotable), the worse case beside the best,
 * and a footnote that says what the number is not. */
const STATS: { label: string; values: { v: string; sub?: string }[]; footnote: string }[] = [
  { label: 'Own speed · median error',
    values: [{ v: '13 %', sub: 'true calibration' }, { v: '20–36 %', sub: 'automatic corners' }],
    footnote: 'KITTI-TEST 12.9 % and Argoverse 2 13.0 % with the true camera calibration: a best case you won’t have. With automatic corners, 20.4 % and 36.4 % (only 11 of 25 Argoverse logs had paint it could use).' },
  { label: 'Own speed · your clicks',
    values: [{ v: '16 %', sub: 'simulated clicks' }],
    footnote: 'Clicks on painted lines simulated from the Argoverse 2 HD map (±3 px): 16.2 %, and positions 10–20 m away off by 1.75 m. Real users’ clicks have not been measured yet.' },
  { label: 'Wrong driver named',
    values: [{ v: '1.5 %', sub: 'before' }, { v: '0.28 %', sub: 'after the rule audit' }],
    footnote: '0.28 % is 9 of 3,200 trials with clicked calibration. Automatic corners 1.0 %; harsh stress tests 0.84 % and 1.4 %. The 1.5 % was an earlier, smaller harness. Most trials abstain: 2,587 of 3,200.' },
  { label: 'Trials per noise source',
    values: [{ v: '3,200' }],
    footnote: '16 rendered crash scenarios × 200, with real measured calibration error injected. Rendered, not real: no public dataset pairs crash video with who was at fault.' },
]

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
  usePageMeta('CrashLens', 'Rebuilds a crash in 3D from one dashcam clip, measures speeds and gaps, and shows which Texas traffic laws apply, with every number traced to a frame.')
  useEffect(() => {
    const id = window.location.hash.slice(1)
    if (id) document.getElementById(id)?.scrollIntoView?.({ block: 'start' })
  }, [])

  return (
    <main>
      {/* hero: centred over a faint grid, then the sample viewer at full container width */}
      <section aria-label="CrashLens" className="relative overflow-hidden">
        <div aria-hidden="true" className="hero-grid pointer-events-none absolute inset-x-0 top-0 h-[560px]" />
        <div className="relative mx-auto max-w-[1200px] px-4 pb-16 pt-16 lg:px-8 lg:pb-24 lg:pt-24">
          <div className="mx-auto max-w-3xl text-center">
            <p className="inline-block rounded-full border border-slate-800 bg-slate-900 px-4 py-1.5 font-mono text-[11px] uppercase tracking-[0.16em] text-slate-400">
              Validated on KITTI · Argoverse 2
            </p>
            <h1 className="display mt-8">Dashcam footage, <span className="accent-italic">quantified.</span></h1>
            <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-500 lg:text-xl">
              Rebuilds the crash in 3D, measures speeds and gaps, and shows which Texas traffic laws apply, with every
              number traced to a frame.
            </p>
            <div className="mt-10 flex flex-wrap justify-center gap-4">
              <ButtonLink href="?page=analyze" size="lg" arrow>Analyze a video</ButtonLink>
              <ButtonLink href="#samples" variant="secondary" size="lg" className="pr-6">See it on a sample <span aria-hidden="true">↓</span></ButtonLink>
            </div>
          </div>
          <div id="samples" className="mt-16 scroll-mt-24">
            <SampleViewer initial="red-light" />
          </div>
          <ul aria-label="Promises" className="mt-8 flex flex-wrap justify-center gap-x-8 gap-y-2 text-sm text-slate-400">
            {PROMISES.map((p) => (
              <li key={p} className="flex items-center gap-2"><span aria-hidden="true" className="text-accent">●</span>{p}</li>
            ))}
          </ul>
        </div>
      </section>

      <GlyphRule />

      {/* validation: a pale teal band of four stat cards */}
      <section aria-label="Validation" id="validation" className="scroll-mt-24 px-4 py-24 lg:px-8 lg:py-32">
        <Reveal className="mx-auto max-w-[1200px] rounded-3xl bg-accent-soft px-6 py-16 lg:px-12 lg:py-20">
          <SectionHeading eyebrow="Validation" title="Measured," accent="not guessed." />
          <div className="mt-12 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            {STATS.map((s) => (
              <div key={s.label} role="group" aria-label={s.label} className="flex flex-col rounded-2xl border border-accent-line/60 bg-white p-6">
                <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-slate-500">{s.label}</p>
                <div className="mt-6 flex flex-wrap items-end gap-x-5 gap-y-2">
                  {s.values.map((x, k) => (
                    <span key={x.v} className="flex items-end gap-5">
                      {k > 0 && <span className="pb-6 text-sm text-slate-500">{s.label.startsWith('Wrong') ? '→' : 'vs'}</span>}
                      <span>
                        <span className="block text-5xl font-light tracking-[-0.04em] text-slate-100">{x.v}</span>
                        {x.sub && <span className="mt-1 block text-xs text-slate-500">{x.sub}</span>}
                      </span>
                    </span>
                  ))}
                </div>
                <p data-footnote className="mt-6 border-t border-slate-800 pt-4 text-sm leading-relaxed text-slate-500">{s.footnote}</p>
              </div>
            ))}
          </div>
          <a href={`${README}#real-world-measurement-accuracy-held-out`} target="_blank" rel="noopener noreferrer"
             className={`mt-10 inline-flex items-center gap-2 rounded text-sm font-semibold text-accent hover:underline ${focusRing}`}>
            Full results, with how each number was measured <span aria-hidden="true">↗</span>
          </a>
        </Reveal>
      </section>

      {/* rebuilt after the checkpoint: what it checks, limits, FAQ, closing */}
      <Section label="What it checks">
        <Checks installed={installed} />
      </Section>

      <Section label="Limits" className="bg-paper">
        <dl className="border border-slate-700">
          {LIMITS.map(([k, v], i) => (
            <div key={k} className={`grid gap-2 p-6 md:grid-cols-[200px_1fr] ${i ? 'border-t border-slate-700' : ''}`}>
              <dt className="font-mono text-xs uppercase tracking-[0.14em] text-slate-500">{k}</dt>
              <dd className="font-mono text-sm text-slate-300">{v}</dd>
            </div>
          ))}
        </dl>
      </Section>

      <Section label="FAQ" id="faq">
        <div className="grid gap-12 lg:grid-cols-[1fr_2fr]">
          <h2 className="h-section">Accuracy, privacy, <span className="accent-italic">limits.</span></h2>
          <Accordion items={FAQ} />
        </div>
      </Section>

      <section aria-label="Next step" className="px-4 pb-8 lg:px-8">
        <DarkPanel className="mx-auto max-w-[1200px] px-6 py-20 text-center lg:py-28">
          <h2 className="display text-white">Less guessing. <span className="accent-italic text-accent-bright">More evidence.</span></h2>
          <p className="mt-6 text-lg text-graphite-muted">Bring one dashcam clip.</p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <ButtonLink href="?page=analyze" variant="light" size="lg" arrow>Analyze a video</ButtonLink>
            <ButtonLink href="?page=samples" variant="outlineLight" size="lg" arrow>See the samples</ButtonLink>
          </div>
        </DarkPanel>
      </section>
    </main>
  )
}
