import type { DetFrame } from '../types'

/** The frame where a tracked vehicle is seen clearest before the crash: its largest box among frames before `before`
 * (the step's "at or after the crash" cutoff). Null if the track has no box there. */
export function clearestView(frames: readonly DetFrame[], track: number, before: number):
  { frame: number; bbox: [number, number, number, number] } | null {
  let best: { frame: number; bbox: [number, number, number, number]; area: number } | null = null
  for (let i = 0; i < Math.min(before, frames.length); i++)
    for (const o of frames[i]?.objects ?? []) {
      if (o.track !== track) continue
      const area = (o.bbox[2] - o.bbox[0]) * (o.bbox[3] - o.bbox[1])
      if (!best || area > best.area) best = { frame: i, bbox: o.bbox, area }
    }
  return best && { frame: best.frame, bbox: best.bbox }
}
