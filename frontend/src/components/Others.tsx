import { Suspense } from 'react'
import { modelFor, sceneModelUrl } from '../config/vehicleModels'
import { otherOpacity, paintColor, smoothedHeading } from '../lib/replay3d'
import { poseAt, toThree } from '../lib/track'
import { useReplay } from '../store'
import type { OtherRoadUser, Vehicle, VehicleTypeInfo } from '../types'
import { VehicleModel } from './VehicleModel'

const PEDESTRIAN_HEIGHT = 1.75

/** One other tracked road user (not A or B): its own model and sampled paint, slightly faded, fainter when tracked
 * only briefly or far from the camera car, and only while it was seen. No label: A and B are the subjects. */
function Other({ other, a, info }: { other: OtherRoadUser; a: Vehicle; info?: VehicleTypeInfo }) {
  const t = useReplay((s) => s.t)
  const p = poseAt(other.track, t)
  const pa = poseAt(a.track, t)
  const opacity = otherOpacity(other.track, t, Math.hypot(p.x - pa.x, p.y - pa.y))
  if (opacity <= 0) return null
  const pedestrian = other.type === 'pedestrian'
  const src = modelFor(other.type)
  const url = src.kind === 'gltf' ? src.url : sceneModelUrl(pedestrian ? 'pedestrian' : 'cone')
  const [x, , z] = toThree(p.x, p.y)
  const [length, width] = other.size
  const height = pedestrian ? PEDESTRIAN_HEIGHT : info?.height_m ?? 1.5
  return (
    <group position={[x, 0, z]} rotation={[0, smoothedHeading(other.track, t), 0]} name={`other-${other.track_id}`}>
      <VehicleModel url={url} length={length} width={width} height={height} paint={paintColor(other.paint)}
                    opacity={opacity} track={pedestrian ? undefined : other.track} castShadow={false} />
    </group>
  )
}

export function Others({ others, a, types }: { others: OtherRoadUser[]; a: Vehicle; types: VehicleTypeInfo[] }) {
  return (
    <Suspense fallback={null}>
      {others.map((o) => (
        <Other key={o.track_id} other={o} a={a} info={types.find((x) => x.id === o.type)} />
      ))}
    </Suspense>
  )
}
