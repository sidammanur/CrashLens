import type { Fact } from '../types'

export function StatusBadge({ status }: { status: Fact['status'] }) {
  if (status === 'measured') return null
  const tone =
    status === 'contested'
      ? 'border-warn-line bg-warn-soft text-warn-ink'
      : 'border-emerald-500/60 bg-emerald-500/15 text-emerald-300'
  return (
    <span className={`rounded-sm border px-2 py-1 text-xs font-semibold uppercase tracking-wide ${tone}`}>
      {status}
    </span>
  )
}
