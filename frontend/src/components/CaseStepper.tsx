import { STEPS } from '../lib/steps'

/** The case's steps, kept on screen under the top bar (sticky). */
export function CaseStepper({ current }: { current: [number, number] }) {
  const [from, to] = current
  return (
    <nav aria-label="Steps" className="sticky top-16 z-20 -mx-4 border-b border-slate-800 bg-slate-900 px-4 py-3 lg:-mx-8 lg:px-8">
      <ol className="flex flex-wrap items-center gap-x-6 gap-y-2 font-mono text-xs uppercase tracking-[0.12em]">
        {STEPS.map((s, k) => (
          <li key={s} className="flex items-center gap-2" aria-current={k >= from && k <= to ? 'step' : undefined}>
            <span className={k >= from && k <= to ? 'text-accent' : 'text-slate-500'}>{k < from ? '✓' : String(k + 1).padStart(2, '0')}</span>
            <span className={k >= from && k <= to ? 'border-b-2 border-accent pb-1 text-slate-100' : k < from ? 'text-slate-300' : 'text-slate-500'}>{s}</span>

          </li>
        ))}
      </ol>
    </nav>
  )
}
