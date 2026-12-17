import { useEffect, useState, type ReactNode } from 'react'
import { usePageMeta } from '../lib/pageMeta'
import { api } from '../api'
import { focusRing } from '../lib/ui'
import { REPO_URL } from './SiteFooter'
import { Accordion, ButtonLink, DarkPanel, Eyebrow, NumberedRow, Reveal, SectionHeading } from './ui'
import { HeroMedia } from './landing/HeroMedia'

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

/** Landing sections sit on a generous rhythm (96-128 px apart). */
function Section({ label, children, className = '', id }: { label: string; children: ReactNode; className?: string; id?: string }) {
  return (
    <section aria-label={label} id={id} className={`scroll-mt-24 py-24 lg:py-32 ${className}`}>
      <Reveal className="mx-auto max-w-[1200px] px-4 lg:px-8">{children}</Reveal>
    </section>
  )
}

// ------------------------------------------------------------------ 5. how it works
function Diagram() {
  const Connector = () => (
    <div aria-hidden="true" className="flex items-center justify-center py-2 lg:py-0">
      <span className="connector-pulse block h-8 w-px bg-accent lg:h-px lg:w-12" />
    </div>
  )
  return (
    <div className="mt-16 grid items-stretch gap-0 lg:grid-cols-[220px_auto_1fr_auto_260px]">
      <div className="rounded-xl border border-dashed border-slate-700 bg-paper p-6">
        <Eyebrow>Inputs</Eyebrow>
        <ul className="mt-6 space-y-4 text-slate-300">
          {['Dashcam video', 'Four calibration clicks', 'Optional evidence: police report, photos, witnesses'].map((x) => (
            <li key={x} className="flex gap-3"><span aria-hidden="true" className="mt-2 h-2 w-2 shrink-0 rounded-full bg-accent-line" />{x}</li>
          ))}
        </ul>
      </div>
      <Connector />
      <div className="grid gap-4">
        <div className="rounded-xl border border-accent-line bg-gradient-to-br from-white to-accent-soft p-6 lg:p-8">
          <p className="font-mono text-xs uppercase tracking-[0.14em] text-accent">01 · Core</p>
          <p className="mt-2 font-serif text-4xl text-slate-100">Reconstruction</p>
          <div className="mt-4 grid gap-6 md:grid-cols-[1fr_1fr]">
            <p className="text-slate-500">Finds both vehicles in every frame, calibrates the road from your clicks, and rebuilds their paths and speeds in metres.</p>
            <ol className="space-y-2 text-sm">
              {[['a', 'Find and follow both vehicles'], ['b', 'Map the video onto the road'], ['c', 'Smooth paths and speeds']].map(([k, t]) => (
                <li key={k} className="flex items-center gap-3 rounded border border-slate-800 bg-slate-900 px-3 py-2">
                  <span className="font-mono text-xs text-accent">{k}</span>{t}
                </li>
              ))}
            </ol>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">
            <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate-500">02 · Rules</p>
            <p className="mt-2 font-serif text-2xl text-slate-100">Rules engine</p>
            <p className="mt-1 text-sm text-slate-500">Texas statutes, applied to the measured facts.</p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">
            <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate-500">03 · Margins</p>
            <p className="mt-2 font-serif text-2xl text-slate-100">Uncertainty</p>
            <p className="mt-1 text-sm text-slate-500">Every fact carries its error; a close call abstains.</p>
          </div>
        </div>
      </div>
      <Connector />
      <div className="rounded-xl bg-graphite p-6 text-graphite-ink">
        <Eyebrow className="text-graphite-muted">Outputs</Eyebrow>
        <ul className="mt-6 space-y-3">
          {['3D replay', 'Fault split with statute citations', 'Evidence report (ZIP)', 'Dispute log'].map((x, k) => (
            <li key={x} className="flex items-center gap-3 rounded border border-graphite-700 bg-graphite-800 px-3 py-2 text-sm">
              <span aria-hidden="true" className={`h-2 w-2 rounded-full ${['bg-accent-bright', 'bg-driverA', 'bg-[#e8a33d]', 'bg-graphite-muted'][k]}`} />{x}
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

// ------------------------------------------------------------------ 6. validation (numbers from docs/resume-numbers.md, quotable rows only)
const STATS = [
  { value: '13%', label: 'median own-speed error with the true camera calibration', detail: 'KITTI-TEST 12.9 % · Argoverse 2 13.0 %', anchor: 'real-world-measurement-accuracy-held-out' },
  { value: '16%', label: 'median own-speed error from a user’s clicks on painted lines', detail: 'Argoverse 2, clicks simulated from the HD map (±3 px) · position 1.75 m at 10–20 m', anchor: 'real-world-measurement-accuracy-held-out' },
  { value: '3,200', label: 'noisy trials per calibration source', detail: '16 rendered crash scenarios × 200, with real measured error injected', anchor: 'fault-layer' },
  { value: '0.28%', label: 'wrong driver with the user’s clicked calibration', detail: 'synthetic crashes, real measured error; the rest correct or abstained', anchor: 'fault-layer' },
] as const

// ------------------------------------------------------------------ 7. what it checks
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
    <div className="mt-16 grid items-start gap-8 lg:grid-cols-[1fr_1.15fr] lg:gap-12">
      <div className="border-t border-slate-800">
        {CHECKS.map((x, k) => (
          <NumberedRow key={x.category} index={k + 1} category={x.category} title={x.title} active={k === active} onSelect={() => setActive(k)}
                       line={<span className="flex flex-wrap gap-x-3">{x.statutes.map((s) => <span key={s} className="font-mono">{s}</span>)}</span>} />
        ))}
      </div>
      <figure className="relative overflow-hidden rounded-2xl bg-graphite">
        <img src={`/landing/renders/${c.render}.jpg`} alt={c.alt} width={1108} height={960} loading="lazy"
             className="aspect-[4/3] w-full object-cover object-bottom" />
        <figcaption className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-4 bg-gradient-to-t from-graphite/90 to-transparent p-6 pt-16">
          <span>
            <span className="eyebrow block text-graphite-muted">{c.category} · 3D replay</span>
            <span className="mt-1 block font-serif text-2xl text-white">{c.caption}</span>
          </span>
          {c.sample && installed.has(c.sample) && (
            <a href={`?case=${c.sample}`} className={`inline-flex h-10 shrink-0 items-center gap-2 rounded-full bg-white px-4 text-sm font-semibold text-slate-100 ${focusRing}`}>
              Explore <span aria-hidden="true">→</span>
            </a>
          )}
        </figcaption>
      </figure>
    </div>
  )
}

// ------------------------------------------------------------------ 8. crash types
const TYPES = [
  { title: 'Rear-end', line: 'Following gap, closing speed and braking.', render: 'rear-end' },
  { title: 'Left turn', line: 'The turn and how soon the oncoming car arrived.', render: 'left-turn' },
  { title: 'Red light', line: 'The light each driver saw at the stop line.', render: 'red-light' },
  { title: 'Lane change', line: 'A move across a lane line before impact.', render: 'lane-change' },
  { title: 'Centre line', line: 'Crossing the line you marked as the centre.', render: 'centre-line' },
] as const

// ------------------------------------------------------------------ 9. why
const WHY = [
  { title: 'Rules you can read', body: 'Every percentage traces to a statute and a measured fact.' },
  { title: 'Abstains instead of guessing', body: 'Low evidence means no verdict: “insufficient evidence”, never a made-up 50/50.' },
  { title: 'Runs on your machine', body: 'Nothing is uploaded: the video and your evidence stay on this computer.' },
  { title: 'Every number has a frame', body: 'Jump from any fact to the moment in the video it was measured.' },
] as const

// ------------------------------------------------------------------ 11. FAQ (answers match the README)
const FAQ = [
  { q: 'Is this legal advice?', a: 'No. CrashLens is an engineering project: the fault split is an evidence summary, not legal advice, not a substitute for an attorney and not an official fault determination.' },
  { q: 'Does my video leave my computer?', a: 'No. The analysis runs on your own computer and uploads stay on this machine. The app’s fonts and 3D models are bundled with it, so opening it contacts no outside server.' },
  { q: 'How accurate is it?', a: 'With the true camera calibration, your own speed is about 13 % off (median, KITTI-TEST and Argoverse 2). From your clicks on painted lines, about 16 %, and positions 10–20 m away about 1.75 m. Margins follow the calibration, so a poor one mostly abstains. On 3,200 synthetic crashes with real measured error, 0.28 % named the wrong driver with clicked calibration.' },
  { q: 'What crashes does it support?', a: 'Two vehicles, one forward-facing camera, Texas statutes. It checks red lights, stop signs, left turns, following distance, lane changes, the centre line, unsafe speed and failure to avoid. A third vehicle in or near contact, or a rear-facing camera, is refused.' },
  { q: 'What happens when it isn’t sure?', a: 'It abstains. No evidence for a primary violation means “insufficient evidence”, never a 50/50 guess. A split built on weak evidence is labelled low confidence with the reasons, and every fact shows how sure it is.' },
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
      {/* 3-4. hero over a faint grid, then the media panel */}
      <section aria-label="CrashLens" className="relative overflow-hidden">
        <div aria-hidden="true" className="hero-grid pointer-events-none absolute inset-0" />
        <div className="relative mx-auto max-w-[1200px] px-4 pb-16 pt-16 text-center lg:px-8 lg:pt-24">
          <p className="mx-auto inline-flex h-8 items-center rounded-full border border-slate-800 bg-slate-900 px-4 font-mono text-xs tracking-[0.14em] text-slate-500">
            VALIDATED ON · KITTI · ARGOVERSE 2
          </p>
          <h1 className="display mx-auto mt-8 max-w-4xl">
            Dashcam footage, <span className="accent-italic">measured.</span>
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-500 lg:text-xl">
            Rebuilds the crash in 3D, measures speeds and gaps, and shows which Texas traffic laws apply, with every number
            traced to a frame.
          </p>
          <p className="mt-4 font-mono text-sm text-slate-300">Detect. Reconstruct. Explain.</p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <ButtonLink href="?page=analyze" size="lg" arrow>Analyze a video</ButtonLink>
            {hasSample && <ButtonLink href={`?case=${SAMPLE_CASE}`} variant="secondary" size="lg" arrow>Explore a sample case</ButtonLink>}
          </div>
        </div>
        <div className="relative mx-auto max-w-[1200px] px-4 pb-8 lg:px-8"><HeroMedia /></div>
      </section>

      <Section label="From one video to a cited answer.">
        <SectionHeading eyebrow="How it works" title="From one video" accent="to a cited answer." />
        <Diagram />
      </Section>

      <section aria-label="Measured. Not guessed." id="validation" className="scroll-mt-24 px-4 lg:px-8">
        <Reveal className="mx-auto max-w-[1280px] rounded-2xl bg-accent-soft px-4 py-16 lg:px-12 lg:py-20">
          <div className="grid gap-12 lg:grid-cols-[320px_1fr]">
            <div>
              <p className="inline-flex h-8 items-center rounded-full bg-white px-4 font-mono text-xs uppercase tracking-[0.14em] text-accent">Validation</p>
              <h2 className="h-section mt-6">Measured. <span className="accent-italic">Not guessed.</span></h2>
              <p className="mt-4 text-slate-500">Held-out real driving data for the measurements; rendered crashes with real measured error for the verdicts.</p>
            </div>
            <ul className="grid gap-4 sm:grid-cols-2">
              {STATS.map((s) => (
                <li key={s.value}>
                  <a href={`${README}#${s.anchor}`} target="_blank" rel="noopener noreferrer"
                     className={`flex h-full flex-col rounded-xl border border-slate-800 bg-slate-900 p-6 hover:border-accent-line ${focusRing}`}>
                    <span className="font-sans text-5xl font-medium tracking-[-0.04em] text-accent">{s.value}</span>
                    <span className="mt-3 font-medium text-slate-100">{s.label}</span>
                    <span className="mt-2 text-sm text-slate-500">{s.detail}</span>
                    <span className="mt-auto pt-4 font-mono text-xs uppercase tracking-[0.14em] text-slate-500">README results ↗</span>
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </Reveal>
      </section>

      <Section label="Texas traffic law, applied line by line.">
        <SectionHeading eyebrow="What it checks" title="Texas traffic law," accent="applied line by line." />
        <Checks installed={installed} />
      </Section>

      <Section label="Same engine. Every angle." className="bg-paper">
        <SectionHeading eyebrow="Crash types" title="Same engine." accent="Every angle." />
        <ul className="mt-16 grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-5">
          {TYPES.map((t, k) => (
            <li key={t.title} className="relative aspect-[3/4] overflow-hidden rounded-xl bg-graphite">
              <img src={`/landing/renders/${t.render}.jpg`} alt="" width={1108} height={960} loading="lazy"
                   className="absolute inset-0 h-full w-full object-cover object-bottom" />
              <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-graphite via-graphite/80 to-transparent p-4 pt-20">
                <p className="font-mono text-xs text-graphite-muted">{String(k + 1).padStart(2, '0')}</p>
                <p className="mt-1 font-serif text-xl text-white">{t.title}</p>
                <p className="mt-1 text-sm text-graphite-muted">{t.line}</p>
              </div>
            </li>
          ))}
        </ul>
      </Section>

      <Section label="What sets it apart.">
        <div className="grid gap-12 lg:grid-cols-[1fr_2fr]">
          <SectionHeading eyebrow="Why CrashLens" title="What sets it" accent="apart." />
          <ul className="grid gap-4 sm:grid-cols-2">
            {WHY.map((w, k) => (
              <li key={w.title} className="rounded-xl border border-slate-800 bg-slate-900 p-6">
                <p className="font-mono text-xs text-accent">{String(k + 1).padStart(2, '0')}</p>
                <p className="mt-2 font-serif text-2xl text-slate-100">{w.title}</p>
                <p className="mt-2 text-slate-500">{w.body}</p>
              </li>
            ))}
          </ul>
        </div>
      </Section>

      <div className="mx-auto max-w-[1200px] px-4 lg:px-8">
        <div className="flex flex-col items-start justify-between gap-6 rounded-xl border border-slate-800 bg-slate-900 p-6 md:flex-row md:items-center">
          <div>
            <Eyebrow>Privacy &amp; licensing</Eyebrow>
            <p className="mt-2 text-lg font-medium text-slate-100">Local-only processing · Source on GitHub · Not legal advice</p>
          </div>
          <ButtonLink href="?page=credits" variant="secondary">Credits &amp; licenses <span aria-hidden="true">↗</span></ButtonLink>
        </div>
      </div>

      <Section label="Accuracy, privacy, limits.">
        <div className="grid gap-12 lg:grid-cols-[1fr_2fr]">
          <div>
            <Eyebrow>Before you ask</Eyebrow>
            <h2 className="h-section mt-4">Accuracy, privacy, limits.</h2>
          </div>
          <Accordion items={FAQ} />
        </div>
      </Section>

      <section aria-label="Less guessing. More evidence." className="px-4 lg:px-8">
        <DarkPanel className="mx-auto max-w-[1200px] px-6 py-20 text-center lg:py-28">
          <Eyebrow className="text-graphite-muted">Next step</Eyebrow>
          <h2 className="display mt-4 text-white">Less guessing. <span className="accent-italic text-accent-bright">More evidence.</span></h2>
          <p className="mt-6 text-lg text-graphite-muted">Bring one dashcam clip.</p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <ButtonLink href="?page=analyze" variant="light" size="lg" arrow>Analyze a video</ButtonLink>
            {hasSample && <ButtonLink href={`?case=${SAMPLE_CASE}`} variant="outlineLight" size="lg" arrow>Explore a sample case</ButtonLink>}
          </div>
        </DarkPanel>
      </section>
    </main>
  )
}
