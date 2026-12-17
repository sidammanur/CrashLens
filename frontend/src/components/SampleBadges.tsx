/** How the samples behind a fact were known: square mono badges (measured, filled in over a short gap, assumed). */
const KINDS = [
  ['measured', 'MEASURED', 'border-accent text-accent'],
  ['interpolated', 'FILLED IN', 'border-slate-600 text-slate-400'],
  ['assumed', 'ASSUMED', 'border-warn-line text-warn-ink'],
] as const

export function SampleBadges({ evidence }: { evidence: Record<string, unknown> }) {
  const k = evidence.samples as Record<string, number> | undefined
  if (!k) return null
  const shown = KINDS.filter(([key]) => (k[key] ?? 0) > 0)
  if (shown.length === 0) return null
  return (
    <span className="mt-2 flex flex-wrap gap-1">
      {shown.map(([key, label, cls]) => (
        <span key={key} className={`border px-2 py-0.5 font-mono text-xs tracking-[0.1em] ${cls}`}>{`${label} ${k[key]}`}</span>
      ))}
    </span>
  )
}
