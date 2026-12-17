import { confidenceReason } from '../lib/plain'
import { pct } from '../lib/format'
import { useTween } from '../lib/useTween'
import { Badge } from './ui'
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
      <section aria-label="Fault split" className="bg-warn-soft p-6 lg:p-8">
        <div className="flex flex-wrap items-center gap-3">
          <p className="eyebrow">Fault split</p>
          <Badge tone="warn">Insufficient evidence</Badge>
        </div>
        <h2 className="mt-4 font-serif text-4xl font-normal leading-tight text-slate-100">Not enough evidence</h2>
        <p className="mt-3 text-slate-300">
          No rule fired for either driver, so CrashLens will not guess a split. Add evidence or dispute a fact
          below to continue.
        </p>
      </section>
    )
  }

  const aPct = a * 100
  const lead: 'A' | 'B' = split.B > split.A ? 'B' : 'A'
  const low = !!lowConfidence && lowConfidence.length > 0
  return (
    <section aria-label="Fault split" className="p-6 lg:p-8">
      <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate-500">Fault split · from the measured facts</p>
      <h2 aria-label={split.A === split.B ? 'Shared equally: 50% each' : `Driver ${lead}: ${pct(split[lead])}% responsible`}
          className="mt-4 flex items-baseline gap-2 text-slate-100">
        <span className={`font-mono text-2xl ${split.A === split.B ? 'text-slate-500' : lead === 'A' ? 'text-driverA' : 'text-driverB'}`}>
          {split.A === split.B ? 'A = B · ' : `${lead} · `}
        </span>
        <span data-numeral className="font-sans text-7xl font-extralight leading-none tracking-[-0.04em] lg:text-8xl">
          {split.A === split.B ? '50' : pct(split[lead])}
        </span>
        <span className="font-mono text-lg text-slate-500">%</span>
      </h2>
      <p className="mb-6 mt-3 font-mono text-sm text-slate-500">
        <span className={`font-mono ${low ? 'text-warn-ink' : 'text-emerald-300'}`}>{low ? 'Low confidence' : 'Normal confidence'}</span>
        {' · '}every fact moved by its own measurement error
      </p>
      {lowConfidence && lowConfidence.length > 0 && (
        <div role="note" className="mb-4 rounded border border-warn-line bg-warn-soft p-3 text-sm text-warn-ink">
          <p className="font-semibold">
            {split.B > split.A ? 'B' : 'A'} likely primarily responsible: low confidence
          </p>
          <ul className="ml-4 mt-1 list-disc text-xs">{lowConfidence.map((r) => <li key={r}>{confidenceReason(r)}</li>)}</ul>
        </div>
      )}
      <div className="mb-3 flex items-baseline gap-6 font-mono tabular-nums">
        <span className="text-2xl text-driverA" data-testid="pct-a">
          A {Math.round(aPct)}%
        </span>
        <span className="text-2xl text-driverB" data-testid="pct-b">
          B {Math.round(100 - aPct)}%
        </span>
      </div>
      <div
        role="img"
        aria-label={`Driver A ${pct(split.A)} percent, Driver B ${pct(split.B)} percent`}
        className="relative h-3 overflow-hidden rounded-full bg-driverB"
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
      <div className="relative mt-1 h-4 text-xs uppercase tracking-wide text-slate-500">
        <span className="absolute left-1/2 -translate-x-1/2">50% line</span>
      </div>
      {range && (
        <p className="mt-2 font-mono text-sm text-slate-400">
          Plausible range given evidence uncertainty: A {pct(range.A[0])}–{pct(range.A[1])}% · B {pct(range.B[0])}–
          {pct(range.B[1])}%
        </p>
      )}
      {recovery && (
        <p
          className={`mt-4 rounded border px-3 py-2 text-sm ${
            recovery.barred
              ? 'border-red-800 bg-red-950 text-red-200'
              : 'border-emerald-800 bg-emerald-950 text-emerald-100'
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
