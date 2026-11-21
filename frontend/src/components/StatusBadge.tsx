import type { Fact } from '../types'

export function StatusBadge({ status }: { status: Fact['status'] }) {
  if (status === 'measured') return null
  const tone =
    status === 'contested'
      ? 'border-amber-500/60 bg-amber-500/15 text-amber-300'
      : 'border-emerald-500/60 bg-emerald-500/15 text-emerald-300'
  return (
    <span className={`rounded-sm border px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${tone}`}>
      {status}
    </span>
  )
}
