import { useEffect, useState } from 'react'
import { usePageMeta } from '../lib/pageMeta'
import { focusRing } from '../lib/ui'
import { REPO_URL } from './SiteFooter'
import { Accordion, ButtonLink, DarkPanel, NumberedRow, Reveal, SectionHeading } from './ui'
import { SampleViewer } from './viewer/SampleViewer'
import { asset } from '../lib/asset'

const README = `${REPO_URL}/blob/main/README.md`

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

/** The thin connector between the How-it-works cards; a subtle pulse runs along it under normal motion. */
function Connector() {
  return (
    <div aria-hidden="true" className="flex items-center justify-center py-1 lg:py-0">
      <span className="connector-pulse block h-6 w-px bg-accent lg:h-px lg:w-10" />
    </div>
  )
}

/** Validation cards: every number from docs/resume-numbers.md (rows marked quotable), the worse case beside the best,
 * and a footnote that says what the number is not. */
const STATS: { label: string; values: { v: string; sub?: string }[]; footnote: string; limitation?: boolean }[] = [
  { label: 'Own speed · median error',
    values: [{ v: '13 %', sub: 'true calibration' }, { v: '20–36 %', sub: 'automatic corners' }],
    footnote: 'KITTI-TEST 12.9 % and Argoverse 2 13.0 % with the true camera calibration: a best case you won’t have. With automatic corners, 20.4 % and 36.4 % (only 11 of 25 Argoverse logs had paint it could use).' },
  { label: 'Own speed · your clicks',
    values: [{ v: '16 %', sub: 'simulated clicks' }],
    footnote: 'Clicks on painted lines simulated from the Argoverse 2 HD map (±3 px): 16.2 %, and positions 10–20 m away off by 1.75 m. Real users’ clicks have not been measured yet.' },
  { label: 'Wrong driver named',
    values: [{ v: '1.5 %', sub: 'before' }, { v: '0.19 %', sub: 'now' }],
    footnote: '0.19 % is 6 of 3,200 trials with clicked calibration. Automatic corners 0.94 %; harsh stress tests 0.31 % and 1.47 %. The 1.5 % was an earlier, smaller harness. Most trials abstain: 2,461 of 3,200.',
    limitation: true },
  { label: 'Trials per noise source',
    values: [{ v: '3,200' }],
    footnote: '16 rendered crash scenarios × 200, with real measured calibration error injected. Rendered, not real: no public dataset pairs crash video with who was at fault.' },
]

/** Each rule's synthetic sample in the viewer (public/samples/); null: no reconstructed sample yet, show the render. */
const CHECKS = [
  { category: 'Red lights & stop signs', title: 'Ran a red light · failed to stop', statutes: ['§ 544.007', '§ 545.153'], render: 'red-light', sample: 'red-light',
    alt: 'CrashLens’s reconstruction of the rendered red-light sample: cross traffic enters the intersection on red', caption: 'The light each driver saw, read at the stop line.' },
  { category: 'Left turns', title: 'Failed to yield on a left turn', statutes: ['§ 545.152'], render: 'left-turn', sample: 'left-turn',
    alt: 'CrashLens’s reconstruction of the rendered left-turn sample: an oncoming car turns across the camera car’s path', caption: 'The turn, and how soon the oncoming car arrived.' },
  { category: 'Following distance', title: 'Followed too closely', statutes: ['§ 545.062'], render: 'rear-end', sample: 'rear-end',
    alt: 'CrashLens’s reconstruction of the rendered rear-end sample: the camera car closes on the car ahead', caption: 'The gap in seconds, and whether a stop was possible.' },
  { category: 'Lane changes & center line', title: 'Unsafe lane change · left of center', statutes: ['§ 545.060', '§ 545.051'], render: 'lane-change', sample: 'lane-change',
    alt: 'CrashLens’s reconstruction of the rendered lane-change sample: a car cuts in from the next lane just ahead of the camera car', caption: 'A move across a lane line, or over the center line you marked.' },
] as const

/** What the code concluded on each sample (public/samples/index.json): the verdict, or why it abstained. */
function useOutcomes(): Record<string, string> {
  const [out, setOut] = useState<Record<string, string>>({})
  useEffect(() => {
    let alive = true
    fetch(asset('/samples/index.json')).then((r) => (r.ok ? r.json() : null))
      .then((d: { samples: { slug: string; caption?: string; abstain_note?: string }[] } | null) => {
        if (alive && d) setOut(Object.fromEntries(d.samples.map((s) => [s.slug, s.abstain_note ?? s.caption ?? ''])))
      }).catch(() => undefined)
    return () => { alive = false }
  }, [])
  return out
}

function Checks() {
  const [active, setActive] = useState(0)
  const outcomes = useOutcomes()
  const c = CHECKS[active]
  return (
    <div className="grid items-start gap-8 lg:grid-cols-[1fr_1.15fr] lg:gap-12">
      <div className="border-t border-slate-800">
        {CHECKS.map((x, k) => (
          <NumberedRow key={x.category} index={k + 1} category={x.category} title={x.title} active={k === active} onSelect={() => setActive(k)}
                       line={<span className="flex flex-wrap gap-x-3">{x.statutes.map((st) => <span key={st} className="font-mono">{st}</span>)}</span>} />
        ))}
      </div>
      <figure className="overflow-hidden rounded-2xl border border-slate-800 bg-graphite">
        <img src={asset(`/landing/rules/${c.sample}.jpg`)} alt={c.alt} width={1200} height={551} loading="lazy" className="aspect-[1200/551] w-full object-cover" />
        <figcaption className="flex items-end justify-between gap-4 p-6">
          <span>
            <span className="block font-mono text-xs uppercase tracking-[0.14em] text-graphite-muted">{c.category} · reconstruction of the rendered sample</span>
            <span className="mt-1 block font-serif text-2xl text-white">{c.caption}</span>
            {outcomes[c.sample] && <span className="mt-2 block font-mono text-xs text-graphite-muted">On this sample: {outcomes[c.sample]}</span>}
          </span>
          <a href={`?sample=${c.sample}#samples`} className={`inline-flex h-10 shrink-0 items-center gap-2 rounded-full bg-white px-4 text-sm font-semibold text-slate-100 ${focusRing}`}>
            See it in the viewer →
          </a>
        </figcaption>
      </figure>
    </div>
  )
}

const LIMITS = [
  'One front camera, in a car that was in the crash',
  'Two vehicles; a third in contact is refused',
  'Texas statutes only',
  'Calibration is the main error source',
  'An evidence summary, not legal advice',
] as const

const HOW = {
  inputs: ['Dashcam video', 'Four calibration clicks', 'Optional evidence: police report, photos, witnesses'],
  reconstruction: 'Both vehicles found in every frame, the road calibrated from your clicks, paths and speeds rebuilt in metres.',
  rules: 'Texas statutes as readable rules, applied to the measured facts.',
  uncertainty: 'Every fact carries its error; a close call abstains.',
  outputs: ['3D replay', 'Fault split with statute citations', 'Evidence report', 'Dispute log'],
}

const WHY = [
  { title: 'Rules you can read', body: 'Eight rules in one plain file (rules.yaml), each tied to a Texas statute. No rule, no fault.' },
  { title: 'Abstains instead of guessing', body: 'Weak evidence gives “insufficient evidence” or a range, never a 50/50 guess or a confident number it can’t back.' },
  { title: 'Runs on your machine', body: 'Detection, reconstruction and the verdict run locally. Your video and evidence never leave this computer.' },
  { title: 'Every number has a frame', body: 'Each speed, gap and light is tied to the frames it was measured from, and jumps there in the video.' },
] as const

const FAQ = [
  { q: 'Is this legal advice?', a: 'No. CrashLens is an engineering project: the fault split is an evidence summary, not legal advice, not a substitute for an attorney and not an official fault determination.' },
  { q: 'Does my video leave my computer?', a: 'No. The analysis runs on your own computer and uploads stay on this machine. The app’s fonts and 3D models are bundled with it, so opening it contacts no outside server.' },
  { q: 'How accurate is it?', a: 'With the true camera calibration, your own speed is about 13 % off (median, KITTI-TEST and Argoverse 2). From your clicks on painted lines, about 16 %, and positions 10–20 m away about 1.75 m. With automatic corners, 20–36 %. Margins follow the calibration, so a poor one mostly abstains. On 3,200 synthetic crashes with real measured error, 0.19 % named the wrong driver with clicked calibration (see the known limitation in the README).' },
  { q: 'What crashes does it support?', a: 'Two vehicles, one forward-facing camera, Texas statutes. It checks red lights, stop signs, left turns, following distance, lane changes, the center line, unsafe speed and failure to avoid. A third vehicle in or near contact, or a rear-facing camera, is refused.' },
  { q: 'What happens when it isn’t sure?', a: 'It abstains. No evidence for a primary violation means “insufficient evidence”, never a 50/50 guess. A split built on weak evidence is labelled low confidence, shown as a range rather than one number, with the reasons.' },
  { q: 'Can I add a police report?', a: 'Yes: a Texas CR-3 crash report, photos, witness statements, a second video or other documents. Evidence fills in what the video can’t see, or is shown as a conflict with both values; it never silently overrides what the video measured.' },
] as const

export function Landing() {
  usePageMeta('CrashLens', 'Rebuilds a crash in 3D from one dashcam clip, measures speeds and gaps, and shows which Texas traffic laws apply, with every number traced to a frame.')
  useEffect(() => {
    const id = window.location.hash.slice(1)
    if (id) document.getElementById(id)?.scrollIntoView?.({ block: 'start' })
  }, [])

  return (
    <main>
      {/* hero: the claim, then a still of a reconstruction (no live 3D here: the one viewer is in Samples, below) */}
      <section aria-label="CrashLens" className="relative overflow-hidden">
        <div aria-hidden="true" className="hero-grid pointer-events-none absolute inset-x-0 top-0 h-[520px]" />
        <div className="relative mx-auto max-w-[1200px] px-4 pb-16 pt-12 lg:px-8 lg:pb-20 lg:pt-20">
          <div className="max-w-3xl">
            <h1 className="display">Dashcam footage, <span className="accent-italic">quantified.</span></h1>
            <p className="mt-6 max-w-xl text-lg text-slate-500 lg:text-xl">
              Rebuilds the crash in 3D, measures speeds and gaps, and shows which Texas traffic laws apply, with every
              number traced to a frame.
            </p>
            <div className="mt-10 flex flex-wrap gap-4">
              <ButtonLink href="?page=analyze" size="lg" arrow>Analyze a video</ButtonLink>
              <ButtonLink href="#samples" variant="secondary" size="lg" className="pr-6">See it on a sample <span aria-hidden="true">↓</span></ButtonLink>
            </div>
            <a href="#validation" className={`mt-8 inline-block rounded font-mono text-xs uppercase tracking-[0.16em] text-slate-500 hover:text-slate-100 ${focusRing}`}>
              Validated on KITTI · Argoverse 2 <span aria-hidden="true">→</span>
            </a>
          </div>
          <figure className="mt-14 overflow-hidden rounded-2xl border border-slate-800 bg-graphite">
            <img src={asset('/landing/hero-reconstruction.jpg')} width={1800} height={827} fetchPriority="high"
                 alt="CrashLens’s 3D reconstruction of the rendered red-light sample: the camera car on green, the other car entering on red"
                 className="aspect-[1800/827] w-full object-cover" />
            <figcaption className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 font-mono text-[11px] uppercase tracking-[0.14em] text-graphite-muted">
              <span>Reconstruction of the rendered red-light sample · a still</span>
              <a href="#samples" className={`rounded text-white hover:underline ${focusRing}`}>Play it in the viewer ↓</a>
            </figcaption>
          </figure>
        </div>
      </section>

      {/* samples: the one live viewer, full width */}
      <section aria-label="Samples" id="samples" className="scroll-mt-24 border-t border-slate-800 bg-paper py-20 lg:py-24">
        <div className="mx-auto max-w-[1200px] px-4 lg:px-8">
          <SectionHeading eyebrow="Samples" title="The footage, the reconstruction," accent="and how close it gets." />
          <div className="mt-10"><SampleViewer initial="red-light" deepLink /></div>
          <p className="mt-6 text-sm text-slate-500">Runs on your computer. Videos are never uploaded. Open source. Not legal advice.</p>
        </div>
      </section>

      <section aria-label="How it works" id="how-it-works" className="scroll-mt-24 py-24 lg:py-32">
        <Reveal className="mx-auto max-w-[1200px] px-4 lg:px-8">
          <SectionHeading eyebrow="How it works" title="One video in." accent="A cited answer out." />
          <div className="mt-14 grid items-stretch gap-4 lg:grid-cols-[1fr_auto_1.4fr_auto_1fr]">
            <div className="rounded-2xl border border-dashed border-slate-700 bg-white p-6">
              <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate-500">Inputs</p>
              <ul className="mt-6 space-y-3 text-slate-300">{HOW.inputs.map((x) => <li key={x}>{x}</li>)}</ul>
            </div>
            <Connector />
            <div className="rounded-2xl border border-accent-line bg-gradient-to-br from-white to-accent-soft p-6">
              <p className="font-mono text-xs uppercase tracking-[0.14em] text-accent">Reconstruction</p>
              <p className="mt-4 text-slate-300">{HOW.reconstruction}</p>
              <div className="mt-6 grid gap-3 sm:grid-cols-2">
                {[['Rules engine', HOW.rules], ['Uncertainty', HOW.uncertainty]].map(([t, b]) => (
                  <div key={t} className="rounded-xl border border-slate-800 bg-white p-4">
                    <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-slate-500">{t}</p>
                    <p className="mt-2 text-sm text-slate-400">{b}</p>
                  </div>
                ))}
              </div>
            </div>
            <Connector />
            <div className="rounded-2xl bg-graphite p-6 text-graphite-ink">
              <p className="font-mono text-xs uppercase tracking-[0.14em] text-graphite-muted">Outputs</p>
              <ul className="mt-6 space-y-3 text-white">{HOW.outputs.map((x) => <li key={x}>{x}</li>)}</ul>
            </div>
          </div>
        </Reveal>
      </section>

      <GlyphRule />

      {/* validation: a pale teal band of four stat cards */}
      <section aria-label="Validation" id="validation" className="scroll-mt-24 px-4 py-24 lg:px-8 lg:py-32">
        <Reveal className="mx-auto max-w-[1200px] rounded-2xl bg-accent-soft px-6 py-16 lg:px-12 lg:py-20">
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
                {s.limitation && (
                  <a href={`${README}#known-limitation`} target="_blank" rel="noopener noreferrer"
                     className={`mt-3 inline-flex rounded text-sm font-semibold text-accent hover:underline ${focusRing}`}>Known limitation ↗</a>
                )}
              </div>
            ))}
          </div>
          <a href={`${README}#real-world-measurement-accuracy-held-out`} target="_blank" rel="noopener noreferrer"
             className={`mt-10 inline-flex items-center gap-2 rounded text-sm font-semibold text-accent hover:underline ${focusRing}`}>
            Full results, with how each number was measured <span aria-hidden="true">↗</span>
          </a>
        </Reveal>
      </section>

      <section aria-label="What it checks" className="scroll-mt-24 py-24 lg:py-32">
        <Reveal className="mx-auto max-w-[1200px] px-4 lg:px-8">
          <SectionHeading eyebrow="What it checks" title="Four kinds of crash," accent="one rule at a time." />
          <div className="mt-12"><Checks /></div>
        </Reveal>
      </section>

      <GlyphRule />

      <section aria-label="Why CrashLens" className="scroll-mt-24 py-24 lg:py-32">
        <Reveal className="mx-auto max-w-[1200px] px-4 lg:px-8">
          <SectionHeading eyebrow="Why CrashLens" title="Built to be checked," accent="not trusted." />
          <div className="mt-12 grid gap-4 md:grid-cols-2">
            {WHY.map((w, k) => (
              <article key={w.title} className="rounded-2xl border border-slate-800 bg-slate-900 p-8">
                <p className="font-mono text-xs text-slate-500">{String(k + 1).padStart(2, '0')}</p>
                <h3 className="mt-6 text-2xl font-medium tracking-[-0.03em] text-slate-100">{w.title}</h3>
                <p className="mt-3 max-w-md text-slate-500">{w.body}</p>
              </article>
            ))}
          </div>
        </Reveal>
      </section>

      <section aria-label="Limits and FAQ" id="faq" className="scroll-mt-24 bg-paper py-24 lg:py-32">
        <Reveal className="mx-auto max-w-[1200px] px-4 lg:px-8">
          <div className="flex flex-col gap-4 border-y border-slate-800 py-6 lg:flex-row lg:items-baseline lg:gap-8">
            <p className="shrink-0 font-mono text-xs uppercase tracking-[0.14em] text-slate-500">Know the limits</p>
            <ul aria-label="Know the limits" className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-slate-300">
              {LIMITS.map((l) => <li key={l} className="flex items-center gap-2"><span aria-hidden="true" className="text-slate-500">·</span>{l}</li>)}
            </ul>
          </div>
          <div className="mt-20 grid gap-12 lg:grid-cols-[1fr_2fr]">
            <SectionHeading eyebrow="FAQ" title="Accuracy, privacy," accent="limits." />
            <Accordion items={FAQ} />
          </div>
        </Reveal>
      </section>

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
