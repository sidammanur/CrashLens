import { Line } from '@react-three/drei'
import { useMemo } from 'react'
import { lowerIndex, poseAt, toThree } from '../lib/track'
import { useReplay } from '../store'
import type { Vehicle } from '../types'
import { DRIVER_COLOR } from './Car'

export function Trail({ vehicle }: { vehicle: Vehicle }) {
  const t = useReplay((s) => s.t)
  const idx = lowerIndex(vehicle.track, t)
  const settled = useMemo(
    () => vehicle.track.slice(0, idx + 1).map((p) => toThree(p.x, p.y, 0.1)),
    [vehicle.track, idx],
  )
  const now = poseAt(vehicle.track, t)
  const points = [...settled, toThree(now.x, now.y, 0.1)]
  if (points.length < 2) return null
  return <Line points={points} color={DRIVER_COLOR[vehicle.id]} lineWidth={2} transparent opacity={0.8} />
}
