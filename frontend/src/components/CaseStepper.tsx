import { STEPS } from '../lib/steps'

/** The case's steps, kept on screen under the top bar (sticky). */
export function CaseStepper({ current }: { current: number }) {
  return (
    <nav aria-label="Steps" className="sticky top-14 z-20 -mx-4 border-b border-slate-800 bg-slate-900 px-4 py-3 lg:-mx-8 lg:px-8">
      <ol className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
        {STEPS.map((s, k) => (
          <li key={s} className="flex items-center gap-2" aria-current={k === current ? 'step' : undefined}>
            <span className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold ${
              k < current ? 'bg-slate-800 text-slate-300' : k === current ? 'bg-amber-400 text-slate-950' : 'border border-slate-700 text-slate-500'}`}>
              {k < current ? '✓' : k + 1}
            </span>
            <span className={k === current ? 'font-semibold text-slate-100' : k < current ? 'text-slate-300' : 'text-slate-500'}>{s}</span>
            {k < STEPS.length - 1 && <span aria-hidden="true" className="px-1 text-slate-600">›</span>}
          </li>
        ))}
      </ol>
    </nav>
  )
}
