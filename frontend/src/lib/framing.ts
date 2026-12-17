/** Top-down auto-framing: the camera height that fits every vehicle (a circle of radius r around each) into both the
 * vertical and the horizontal field of view, with a margin, centred on them. */
export const MIN_TOP_HEIGHT = 42 // metres: close enough to read the cars, far enough to see the junction
const MARGIN = 1.25 // 25% breathing room around the vehicles

export function topFraming(boxes: readonly { x: number; y: number; r: number }[], fovDeg: number, aspect: number) {
  if (boxes.length === 0) return { cx: 0, cy: 0, height: MIN_TOP_HEIGHT }
  const minX = Math.min(...boxes.map((b) => b.x - b.r)), maxX = Math.max(...boxes.map((b) => b.x + b.r))
  const minY = Math.min(...boxes.map((b) => b.y - b.r)), maxY = Math.max(...boxes.map((b) => b.y + b.r))
  const tan = Math.tan((fovDeg * Math.PI) / 360)
  const halfY = ((maxY - minY) / 2) * MARGIN
  const halfX = ((maxX - minX) / 2) * MARGIN
  const height = Math.max(MIN_TOP_HEIGHT, halfY / tan, halfX / (tan * Math.max(aspect, 0.1)))
  return { cx: (minX + maxX) / 2, cy: (minY + maxY) / 2, height }
}
