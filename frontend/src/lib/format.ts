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

/** The location types in the words the upload form uses. */
export const LOCATION_LABEL: Record<string, string> = {
  intersection_signal: 'Intersection with traffic lights',
  intersection_stop: 'Intersection with stop signs',
  multilane_road: 'Multi-lane road',
  parking_lot: 'Parking lot',
}

export const locationLabel = (t: string): string => LOCATION_LABEL[t] ?? humanize(t)

export function humanize(s: string): string {
  const t = s.replace(/_/g, ' ')
  return t.charAt(0).toUpperCase() + t.slice(1)
}

export function formatReceived(iso: string): string {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? iso : d.toUTCString().replace('GMT', 'UTC')
}

/** "used 2.6–4.9 s · 9 measured, 16 interpolated" from a fact's evidence (T-01): which window and sample types the
 * fact rests on. Null for facts that don't come from a track (e.g. the dashcam's own speed overlay). */
export function evidenceWindow(evidence: Record<string, unknown>): string | null {
  const w = evidence.window_s as [number, number] | undefined
  const k = evidence.samples as Record<string, number> | undefined
  if (!w && !k) return null
  const parts: string[] = []
  if (w) parts.push(`used ${w[0].toFixed(1)}–${w[1].toFixed(1)} s`)
  if (k) {
    const kinds = (['measured', 'interpolated', 'assumed'] as const).filter((x) => (k[x] ?? 0) > 0).map((x) => `${k[x]} ${x}`)
    if (kinds.length) parts.push(kinds.join(', '))
  }
  return parts.join(' · ')
}

/** The same, in plain words for the main screen: "From 2.6–4.9 s of the video (9 moments measured, 16 filled in)". */
export function plainWindow(evidence: Record<string, unknown>): string | null {
  const w = evidence.window_s as [number, number] | undefined
  const k = evidence.samples as Record<string, number> | undefined
  if (!w && !k) return null
  const span = w ? `From ${w[0].toFixed(1)}–${w[1].toFixed(1)} s of the video` : 'From the video'
  if (!k) return span
  const parts = [
    k.measured ? `${k.measured} ${k.measured === 1 ? 'moment' : 'moments'} measured` : '',
    k.interpolated ? `${k.interpolated} filled in over ${k.interpolated === 1 ? 'a short gap' : 'short gaps'}` : '',
    k.assumed ? `${k.assumed} assumed (not visible)` : '',
  ].filter(Boolean)
  return parts.length ? `${span} (${parts.join(', ')})` : span
}
