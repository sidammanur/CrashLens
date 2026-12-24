/** Which kind of dash the lane-line scrubber draws at each time (components/road/LaneScrubber.tsx). */
export type Kind = 'measured' | 'interpolated' | 'assumed'
export interface Sample { t: number; kind?: string | null }

const RANK: Record<Kind, number> = { measured: 0, interpolated: 1, assumed: 2 }
const asKind = (k?: string | null): Kind => (k === 'interpolated' ? 'interpolated' : k === 'assumed' || k === 'unreliable' ? 'assumed' : 'measured')

function kindAt(track: Sample[], t: number): Kind {
  let best = track[0]
  for (const s of track) if (Math.abs(s.t - t) < Math.abs(best.t - t)) best = s
  return best ? asKind(best.kind) : 'assumed'
}

/** The worse of the cars' sample kinds at each dash's time. */
export function dashKinds(tracks: Sample[][], times: number[]): Kind[] {
  return times.map((t) => tracks.map((tr) => kindAt(tr, t)).reduce((a, b) => (RANK[b] > RANK[a] ? b : a), 'measured' as Kind))
}

