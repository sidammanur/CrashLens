import { confidenceReason } from '../lib/plain'
import { pct } from '../lib/format'
import { useTween } from '../lib/useTween'
import type { Recovery, Split, SplitRange } from '../types'

interface Props {
  split: Split | null
  range: SplitRange | null
  recovery: Recovery | null
  lowConfidence?: string[] // reasons the split is low confidence (T-03); empty or undefined = normal
}

export function SplitBar({ split, range, recovery, lowConfidence }: Props) {
  const a = useTween(split ? split.A : 0.5)

  if (!split) {
    return (
      <section aria-label="Fault split" className="rounded-lg border border-amber-700/60 bg-amber-950/30 p-4">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-amber-300">Insufficient evidence</h2>
        <p className="mt-1 text-sm text-slate-300">
          No rule fired for either driver, so CrashLens will not guess a split. Add evidence or dispute a fact
          below to continue.
        </p>
      </section>
    )
  }

  const aPct = a * 100
  return (
    <section aria-label="Fault split" className="rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">Fault split</h2>
      {lowConfidence && lowConfidence.length > 0 && (
        <div role="note" className="mb-3 rounded border border-amber-700/60 bg-amber-950/30 p-2 text-sm text-amber-200">
          <p className="font-semibold">
            {split.B > split.A ? 'B' : 'A'} likely primarily responsible: low confidence
          </p>
          <ul className="ml-4 list-disc text-xs text-amber-100/80">{lowConfidence.map((r) => <li key={r}>{confidenceReason(r)}</li>)}</ul>
        </div>
      )}
      <div className="mb-1 flex items-baseline justify-between font-mono tabular-nums">
        <span className="text-2xl font-semibold text-driverA" data-testid="pct-a">
          A {Math.round(aPct)}%
        </span>
        <span className="text-2xl font-semibold text-driverB" data-testid="pct-b">
          B {Math.round(100 - aPct)}%
        </span>
      </div>
      <div
        role="img"
        aria-label={`Driver A ${pct(split.A)} percent, Driver B ${pct(split.B)} percent`}
        className="relative h-6 overflow-hidden rounded-sm bg-driverB"
      >
        <div className="h-full bg-driverA" style={{ width: `${aPct}%` }} />
        {range && (
          <div
            data-testid="range-band"
            className="absolute top-0 h-full border-x-2 border-white/80 bg-white/25"
            style={{ left: `${range.A[0] * 100}%`, width: `${(range.A[1] - range.A[0]) * 100}%` }}
          />
        )}
        <div className="absolute inset-y-0 left-1/2 w-0.5 bg-white" data-testid="fifty-line" />
      </div>
      <div className="relative mt-1 h-4 text-[10px] uppercase tracking-wide text-slate-400">
        <span className="absolute left-1/2 -translate-x-1/2">50% line</span>
      </div>
      {range && (
        <p className="mt-1 text-xs text-slate-400">
          Plausible range given evidence uncertainty: A {pct(range.A[0])}–{pct(range.A[1])}% · B {pct(range.B[0])}–
          {pct(range.B[1])}%
        </p>
      )}
      {recovery && (
        <p
          className={`mt-3 rounded-md border px-3 py-2 text-sm ${
            recovery.barred
              ? 'border-red-800 bg-red-950/40 text-red-200'
              : 'border-emerald-800 bg-emerald-950/30 text-emerald-100'
          }`}
        >
          <span className="font-semibold">Your recovery (Vehicle {recovery.user_vehicle}). </span>
          {recovery.explanation}{' '}
          <a
            href={recovery.statute_url}
            target="_blank"
            rel="noopener noreferrer"
            className="underline decoration-dotted underline-offset-2"
          >
            {recovery.statute}
          </a>
        </p>
      )}
    </section>
  )
}
