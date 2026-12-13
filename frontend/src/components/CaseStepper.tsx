import type { Stage } from '../types'

const STEPS = ['Upload', 'Impact', 'Mark the lane', 'Results'] as const

/** Which step a pipeline stage belongs to (the processing stages count toward the step they lead to). */
export function stepOf(stage: Stage | undefined, opts: { adjusting?: boolean; calibrating?: boolean } = {}): number {
  if (opts.adjusting) return 1
  if (opts.calibrating) return 2
  switch (stage) {
    case 'uploaded': case 'queued': case 'analyzing': return 0
    case 'awaiting_impact': case 'extracting': return 1
    case 'awaiting_calibration': case 'detecting': return 2
    case 'tracking': case 'reconstructing': case 'judging': case 'done': return 3
    default: return 0
  }
}

/** The case's steps, kept on screen under the top bar (sticky). */
export function CaseStepper({ current }: { current: number }) {
  return (
    <nav aria-label="Steps" className="sticky top-[53px] z-20 -mx-4 border-b border-slate-800 bg-slate-950 px-4 py-2 lg:-mx-6 lg:px-6">
      <ol className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
        {STEPS.map((s, k) => (
          <li key={s} className="flex items-center gap-2" aria-current={k === current ? 'step' : undefined}>
            <span className={`flex h-5 w-5 items-center justify-center rounded-full text-xs font-semibold ${
              k < current ? 'bg-slate-700 text-slate-200' : k === current ? 'bg-amber-400 text-slate-950' : 'border border-slate-700 text-slate-500'}`}>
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
