import type { Fact } from '../types'

export function StatusBadge({ status }: { status: Fact['status'] }) {
  if (status === 'measured') return null
  const tone =
    status === 'contested'
      ? 'border-line2 bg-panel text-accent-text'
      : 'border-ink2/60 bg-ink2/15 text-ink2'
  return (
    <span className={`rounded-sm border px-2 py-1 text-xs font-semibold uppercase tracking-wide ${tone}`}>
      {status}
    </span>
  )
}
