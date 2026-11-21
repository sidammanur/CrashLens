export const MPS_TO_MPH = 2.237

export const mph = (ms: number): number => Math.round(ms * MPS_TO_MPH)
export const pct = (fraction: number): number => Math.round(fraction * 100)

export function formatValue(v: unknown): string {
  if (v !== null && typeof v === 'object') {
    return Object.entries(v as Record<string, unknown>)
      .map(([k, x]) => `${k}: ${formatValue(x)}`)
      .join(', ')
  }
  return String(v)
}

export function formatFields(value: Record<string, unknown>): string {
  return Object.entries(value)
    .map(([k, v]) => `${k}=${formatValue(v)}`)
    .join('  ')
}

export function humanize(s: string): string {
  const t = s.replace(/_/g, ' ')
  return t.charAt(0).toUpperCase() + t.slice(1)
}

export function formatReceived(iso: string): string {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? iso : d.toUTCString().replace('GMT', 'UTC')
}
