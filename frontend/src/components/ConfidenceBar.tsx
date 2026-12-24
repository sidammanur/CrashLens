import { pct } from '../lib/format'

export function ConfidenceBar({ value, label }: { value: number; label: string }) {
  const tone = value >= 0.75 ? 'bg-ink2' : value >= 0.5 ? 'bg-accent-text' : 'bg-bad'
  return (
    <div className="flex items-center gap-2" role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={1} aria-valuenow={value}>
      <div className="h-1.5 w-20 overflow-hidden rounded-full bg-line2">
        <div className={`h-full ${tone}`} style={{ width: `${value * 100}%` }} />
      </div>
      <span className="w-9 font-mono text-xs tabular-nums text-ink2">{pct(value)}%</span>
    </div>
  )
}
