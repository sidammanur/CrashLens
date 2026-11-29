import { Html, useGLTF } from '@react-three/drei'
import { Component, Suspense, useMemo, type ReactNode } from 'react'
import { Color, type Material, Mesh, MeshStandardMaterial, type Object3D } from 'three'
import { mph } from '../lib/format'
import { firstSeen, kindAt, poseAt, preImpactReading, toThree } from '../lib/track'
import { useReplay } from '../store'
import type { Vehicle } from '../types'

export const DRIVER_COLOR = { A: '#2f5fb3', B: '#b3332b' } as const // matches tailwind driverA / driverB

/** glTF models exported from Blender (blender/export_models.py): front along +X, origin under the centre. */
const MODELS: Record<string, { url: string; size: [number, number] }> = {
  car: { url: '/models/car.glb', size: [4.5, 1.8] },
  suv: { url: '/models/suv.glb', size: [4.8, 1.9] },
  pickup: { url: '/models/pickup.glb', size: [5.8, 2.0] },
}
const MODEL_FOR: Record<Vehicle['type'], keyof typeof MODELS> = {
  car: 'car', suv: 'suv', pickup: 'pickup', truck: 'pickup', bus: 'pickup', motorcycle: 'car',
}

function Model({ vehicle }: { vehicle: Vehicle }) {
  const spec = MODELS[MODEL_FOR[vehicle.type] ?? 'car']
  const { scene } = useGLTF(spec.url)
  const obj = useMemo(() => {
    const clone: Object3D = scene.clone(true)
    const tint = new Color(DRIVER_COLOR[vehicle.id])
    clone.traverse((o) => {
      if (!(o instanceof Mesh)) return
      o.castShadow = true
      const mats = (Array.isArray(o.material) ? o.material : [o.material]) as Material[]
      const next = mats.map((m) => {
        if (m.name === 'Paint' && m instanceof MeshStandardMaterial) {
          const c = m.clone()
          c.color = tint
          return c
        }
        return m
      })
      o.material = Array.isArray(o.material) ? next : next[0]
    })
    return clone
  }, [scene, vehicle.id])
  const [length, width] = vehicle.size
  const sx = length / spec.size[0]
  const sz = width / spec.size[1]
  return <primitive object={obj} scale={[sx, (sx + sz) / 2, sz]} />
}

function BoxCar({ vehicle }: { vehicle: Vehicle }) {
  const [length, width] = vehicle.size
  const bodyH = 0.75
  return (
    <>
      <mesh position={[0, 0.35 + bodyH / 2, 0]} castShadow>
        <boxGeometry args={[length, bodyH, width]} />
        <meshStandardMaterial color={DRIVER_COLOR[vehicle.id]} roughness={0.55} />
      </mesh>
      <mesh position={[-length * 0.08, 0.35 + bodyH + 0.3, 0]} castShadow>
        <boxGeometry args={[length * 0.5, 0.6, width * 0.86]} />
        <meshStandardMaterial color="#cbd5e1" roughness={0.3} />
      </mesh>
    </>
  )
}

/** If a model fails to load (offline, missing file), keep showing the box car instead of breaking the replay. */
class ModelBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children
  }
}

export function Car({ vehicle, impactT }: { vehicle: Vehicle; impactT?: number }) {
  const t = useReplay((s) => s.t)
  const pose = poseAt(vehicle.track, t)
  const [length, width] = vehicle.size
  const color = DRIVER_COLOR[vehicle.id]
  const [x, , z] = toThree(pose.x, pose.y)
  const reach = 2 * pose.sigma // translucent box: +2 sigma on each side
  // In a driver's own view the camera sits inside that car; hide it, like a real dashcam frame.
  const isViewer = useReplay((s) => s.camera === (vehicle.id === 'A' ? 'driverA' : 'driverB'))
  if (isViewer) return null
  const fallback = <BoxCar vehicle={vehicle} />
  // Not visible (T-01): before it is first seen, or in a long gap, the car is a faint ghost on a lane-following
  // prior, labelled as such; never drawn as if it were measured.
  const seenAt = firstSeen(vehicle.track)
  const ghost = kindAt(vehicle.track, t) === 'assumed' && (impactT === undefined || t < impactT)
  const pre = impactT !== undefined ? preImpactReading(vehicle.track, impactT) : null
  // The camera car is always in the video; what can be missing is the measurement of its own motion.
  const unseen = vehicle.id === 'A' ? 'own motion not measured' : 'not visible'
  const seenWord = vehicle.id === 'A' ? 'measured from' : 'first seen at'

  return (
    <group position={[x, 0, z]} rotation={[0, pose.heading, 0]} name={`car-${vehicle.id}`}>
      {ghost ? (
        <mesh position={[0, 0.75, 0]} name={`ghost-${vehicle.id}`}>
          <boxGeometry args={[length, 1.4, width]} />
          <meshBasicMaterial color={color} transparent opacity={0.18} depthWrite={false} />
        </mesh>
      ) : (
        <ModelBoundary fallback={fallback}>
          <Suspense fallback={fallback}>
            <Model vehicle={vehicle} />
          </Suspense>
        </ModelBoundary>
      )}
      {/* uncertainty: the rectangle the car could really occupy */}
      <mesh position={[0, 0.06, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[length + 2 * reach, width + 2 * reach]} />
        <meshBasicMaterial color={color} transparent opacity={0.14} depthWrite={false} />
      </mesh>
      <Html position={[0, 3.2, 0]} center zIndexRange={[10, 0]} style={{ pointerEvents: 'none' }}>
        <div
          className="whitespace-nowrap rounded-sm px-1.5 py-0.5 font-mono text-[11px] font-semibold text-white"
          style={{ background: color }}
        >
          {ghost
            ? <span title="Position assumed: the car is not visible in the video here (lane-following prior)">
                {vehicle.id} · {unseen}{seenAt !== null && t < seenAt ? ` · ${seenWord} t = ${seenAt.toFixed(1)} s` : ''}
              </span>
            : impactT !== undefined && t >= impactT
            ? <span title="Last measured (or short-gap) speed at least 0.3 s before contact. After the impact the motion shown is a modelled slide to rest, not measured.">
                {vehicle.id} · {pre ? `${mph(pre.speed)} mph before impact` : 'speed before impact not measured'}
              </span>
            : <span title="Speed at the current replay time">{vehicle.id} · {mph(pose.speed)} mph</span>}
        </div>
      </Html>
    </group>
  )
}

for (const m of Object.values(MODELS)) useGLTF.preload(m.url)
