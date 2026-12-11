import type { RoadView } from '../types'

export const MIN_W = 160
export const MIN_H = 90

/** Keep a road-view crop inside the source frame and at least MIN_W x MIN_H (whole pixels). */
export function clampView(v: RoadView, width: number, height: number): RoadView {
  const w = Math.round(Math.min(width, Math.max(MIN_W, v.w)))
  const h = Math.round(Math.min(height, Math.max(MIN_H, v.h)))
  const x = Math.round(Math.min(width - w, Math.max(0, v.x)))
  const y = Math.round(Math.min(height - h, Math.max(0, v.y)))
  return { x, y, w, h }
}
