import tokens from '../theme/tokens.json'
import { Line, RoundedBox } from '@react-three/drei'
import { Component, Suspense, useEffect, useMemo, type ReactNode } from 'react'
import { poseAt, toThree } from '../lib/track'
import { useReplay } from '../store'
import { proceduralParts } from '../lib/vehicleModel'
import { brakeLightsOn, paintColor, smoothedHeading } from '../lib/replay3d'
import { VehicleModel } from './VehicleModel'
import { vehicleLook, warnMissingModel } from '../lib/vehicleLook'
import { normalizeType } from '../lib/vehicleTypes'
import type { Vehicle, VehicleTypeInfo } from '../types'

/** Driver identity (design B: Okabe-Ito blue and vermillion, darkened for AA text contrast). A and B are told apart by
 * this ring and label colour, never by paint: paint is the vehicle's own sampled colour. */
export const DRIVER_COLOR = { A: tokens.color.carA, B: tokens.color.carB } as const // car A white, car B amber (src/theme/tokens.json)

const PART_COLOR = { glass: '#cbd5e1', dark: '#1f2937', rider: '#334155' } as const

/** Ghosted (position assumed, not visible in the video): the vehicle's own shape, faint. Never drawn as if measured. */
const GHOST = { transparent: true, opacity: 0.28, depthWrite: false } as const

/** Types without a model file (semi, bus, motorcycle; and while a model loads or if it fails): a smooth generic
 * silhouette of the type, sized to it: rounded body and cabin, round wheels. Never a raw box. */
function Silhouette({ vehicle, typeId, height, ghost }: { vehicle: Vehicle; typeId: string; height: number; ghost: boolean }) {
  const [length, width] = vehicle.size
  const parts = useMemo(() => proceduralParts(typeId, length, width, height), [typeId, length, width, height])
  return (
    <>
      {parts.map((p, k) => {
        const color = p.role in PART_COLOR ? PART_COLOR[p.role as keyof typeof PART_COLOR] : p.role === 'wheel' ? PART_COLOR.dark : DRIVER_COLOR[vehicle.id]
        const mat = <meshStandardMaterial color={color} roughness={p.role === 'glass' ? 0.25 : 0.5} metalness={p.role === 'glass' ? 0.1 : 0.05} {...(ghost ? GHOST : {})} />
        if (p.role === 'wheel') {
          const r = p.size[0] / 2
          return (
            <mesh key={k} position={p.pos} rotation={[Math.PI / 2, 0, 0]} castShadow={!ghost}>
              <cylinderGeometry args={[r, r, p.size[2], 20]} />
              {mat}
            </mesh>
          )
        }
        const radius = Math.min(0.25, Math.min(...p.size) * 0.3)
        return (
          <RoundedBox key={k} args={p.size} radius={radius} smoothness={3} position={p.pos} castShadow={!ghost}>
            {mat}
          </RoundedBox>
        )
      })}
    </>
  )
}

/** If a model fails to load (offline, missing file), show the silhouette and say which file, instead of breaking the replay. */
class ModelBoundary extends Component<{ fallback: ReactNode; children: ReactNode; typeId: string; url: string }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  componentDidCatch() {
    warnMissingModel(this.props.typeId, `${this.props.url} failed to load`)
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children
  }
}

export function Car({ vehicle, impactT, info, brakeOnset }: {
  vehicle: Vehicle; impactT?: number; info?: VehicleTypeInfo; brakeOnset?: number
}) {
  const t = useReplay((s) => s.t)
  const pose = poseAt(vehicle.track, t)
  const heading = smoothedHeading(vehicle.track, t)
  const [length, width] = vehicle.size
  const color = DRIVER_COLOR[vehicle.id]
  const [x, , z] = toThree(pose.x, pose.y)
  const reach = 2 * pose.sigma // the footprint the car could really occupy: +2 sigma on each side
  // In a driver's own view the camera sits inside that car; hide it, like a real dashcam frame. (Its label is drawn
  // by VehicleLabels.)
  const isViewer = useReplay((s) => s.camera === (vehicle.id === 'A' ? 'driverA' : 'driverB'))
  const typeId = normalizeType(vehicle.type)
  const hasModel = vehicleLook(vehicle, 0).shape === 'model'
  useEffect(() => { if (!hasModel) warnMissingModel(typeId) }, [hasModel, typeId])
  const height = info?.height_m ?? 1.5
  // Not visible (T-01): before it is first seen, or in a long gap, the vehicle is a faint ghost of its own shape on a
  // lane-following prior, labelled as such; never drawn as if it were measured.
  const look = vehicleLook(vehicle, t, impactT)
  const ghost = look.ghost
  const fallback = <Silhouette vehicle={vehicle} typeId={typeId} height={height} ghost={ghost} />
  const ring = (pad: number): [number, number, number][] => {
    const hx = length / 2 + pad
    const hz = width / 2 + pad
    return [[-hx, 0.07, -hz], [hx, 0.07, -hz], [hx, 0.07, hz], [-hx, 0.07, hz], [-hx, 0.07, -hz]]
  }

  return (
    <group position={[x, 0, z]} rotation={[0, heading, 0]} name={`car-${vehicle.id}`} visible={!isViewer}>
      <group name={ghost ? `ghost-${vehicle.id}` : `body-${vehicle.id}`}>
        {look.shape === 'model' ? (
          <ModelBoundary fallback={fallback} typeId={typeId} url={look.url}>
            <Suspense fallback={fallback}>
              <VehicleModel url={look.url} length={length} width={width} height={height}
                            paint={paintColor(vehicle.paint)} opacity={ghost ? 0.28 : 1} track={vehicle.track}
                            brake={!ghost && impactT !== undefined && brakeLightsOn(brakeOnset, impactT, t)} />
            </Suspense>
          </ModelBoundary>
        ) : fallback}
      </group>
      {/* identity: a ground ring in the driver's colour (dashed while the position is assumed) */}
      <Line points={ring(0.45)} color={color} lineWidth={2.5} dashed={ghost} dashSize={0.6} gapSize={0.4} />
      {/* uncertainty: the footprint the car could really occupy, widening with the position error */}
      <mesh position={[0, 0.05, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[length + 2 * reach, width + 2 * reach]} />
        <meshBasicMaterial color={color} transparent opacity={0.12} depthWrite={false} />
      </mesh>
    </group>
  )
}
