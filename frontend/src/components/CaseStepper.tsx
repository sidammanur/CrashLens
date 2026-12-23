import { STEPS } from '../lib/steps'

/** The case's steps, kept on screen under the top bar (sticky) from 768 px; on phones it wraps to three lines and
 * would cover the video while scrolling, so there it scrolls away with the page. */
export function CaseStepper({ current }: { current: [number, number] }) {
  const [from, to] = current
  return (
    <nav aria-label="Steps" className="relative z-20 md:sticky md:top-16 -mx-4 border-b border-line bg-panel px-4 py-3 lg:-mx-8 lg:px-8">
      <ol className="t-small flex flex-wrap items-center gap-x-6 gap-y-2 font-sans">
        {STEPS.map((s, k) => (
          <li key={s} className="flex items-center gap-2" aria-current={k >= from && k <= to ? 'step' : undefined}>
            <span className={k >= from && k <= to ? 't-label text-ink' : 'text-ink3'}>{k < from ? '✓' : String(k + 1)}</span>
            <span className={k >= from && k <= to ? 't-label border-b-2 border-accent pb-1 text-ink' : k < from ? 'text-ink2' : 'text-ink3'}>{s}</span>

          </li>
        ))}
      </ol>
    </nav>
  )
}
