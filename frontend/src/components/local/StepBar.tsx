import { STEPS, type StepIndex } from '../../lib/steps'

/** The step bar: a lane line with a car on it, solid behind the car and dashed ahead. A finished step can be clicked to
 * go back to it (when `onBack` allows it). `progress` (0-1) moves the car between the current step and the next. */
export function StepBar({ current, progress = 0, onBack }: { current: StepIndex; progress?: number; onBack?: (step: StepIndex) => void }) {
  const n = STEPS.length - 1
  const pos = Math.min(1, (current + Math.max(0, Math.min(1, progress))) / n) * 100
  return (
    <nav aria-label="Steps" className="relative mt-2">
      <div className="relative h-6" aria-hidden="true">
        <div className="absolute left-0 top-1/2 h-0.5 -translate-y-1/2 bg-accent/70" style={{ width: `${pos}%` }} />
        <div className="absolute right-0 top-1/2 h-0.5 -translate-y-1/2"
             style={{ left: `${pos}%`, background: 'repeating-linear-gradient(90deg, #4A514B 0 16px, transparent 16px 30px)' }} />
        <svg className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2 transition-[left] duration-500" style={{ left: `${pos}%` }}
             width="34" height="16" viewBox="0 0 34 16"><rect width="34" height="16" rx="3" fill="#E8EBE5" /><path d="M9 3V13M24 3V13" stroke="#0B0C0B" strokeWidth="3" /></svg>
      </div>
      <ol className="mt-1 flex justify-between text-[13px]">
        {STEPS.map((name, k) => {
          const done = k < current
          const here = k === current
          const back = done && onBack && k > 0
          return (
            <li key={name} aria-current={here ? 'step' : undefined} className={here ? 'text-ink' : done ? 'text-ink2' : 'text-ink3'}>
              {back ? (
                <button type="button" onClick={() => onBack!(k as StepIndex)} className="min-h-[44px] underline-offset-4 hover:text-ink hover:underline">
                  {name}<span className="sr-only">: go back to this step</span>
                </button>
              ) : <span className="inline-flex min-h-[44px] items-center">{name}{done && <span className="sr-only"> (done)</span>}</span>}
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
