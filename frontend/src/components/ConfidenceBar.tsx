import { pct } from '../lib/format'

export function ConfidenceBar({ value, label }: { value: number; label: string }) {
  const tone = value >= 0.75 ? 'bg-emerald-500' : value >= 0.5 ? 'bg-amber-400' : 'bg-red-500'
  return (
    <div className="flex items-center gap-2" role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={1} aria-valuenow={value}>
      <div className="h-1.5 w-20 overflow-hidden rounded-full bg-slate-700">
        <div className={`h-full transition-all duration-500 ${tone}`} style={{ width: `${value * 100}%` }} />
      </div>
      <span className="w-9 font-mono text-xs tabular-nums text-slate-300">{pct(value)}%</span>
    </div>
  )
}
