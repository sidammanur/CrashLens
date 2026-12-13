import { Html, RoundedBox, useGLTF } from '@react-three/drei'
import { Component, Suspense, useEffect, useMemo, type ReactNode } from 'react'
import { Box3, Color, type Material, Mesh, MeshStandardMaterial, type Object3D, Vector3 } from 'three'
import { mph } from '../lib/format'
import { firstSeen, poseAt, preImpactReading, toThree } from '../lib/track'
import { useReplay } from '../store'
import { fitScale, proceduralParts } from '../lib/vehicleModel'
import { vehicleLook, warnMissingModel } from '../lib/vehicleLook'
import { normalizeType } from '../lib/vehicleTypes'
import type { Vehicle, VehicleTypeInfo } from '../types'

export const DRIVER_COLOR = { A: '#2f5fb3', B: '#b3332b' } as const // matches tailwind driverA / driverB

/** Lighter than the label colour: the CC0 models are textured, and the tint multiplies the texture. */
const TINT = { A: '#7fa6ec', B: '#ec8b84' } as const
const PART_COLOR = { glass: '#cbd5e1', dark: '#1f2937', rider: '#334155' } as const

/** A CC0 model file (Kenney Car Kit: front +Z), turned to face +X, scaled to the vehicle's footprint and its type's
 * height, origin on the ground under the centre, tinted blue (A) or red (B). */
function GltfModel({ vehicle, url, height, ghost }: { vehicle: Vehicle; url: string; height: number; ghost: boolean }) {
  const { scene } = useGLTF(url)
  const fitted = useMemo(() => {
    const clone: Object3D = scene.clone(true)
    const tint = new Color(TINT[vehicle.id])
    clone.traverse((o) => {
      if (!(o instanceof Mesh)) return
      o.castShadow = !ghost
      const mats = (Array.isArray(o.material) ? o.material : [o.material]) as Material[]
      const next = mats.map((m) => {
        if (!(m instanceof MeshStandardMaterial)) return m
        const c = m.clone()
        c.color = tint
        if (ghost) Object.assign(c, GHOST)
        return c
      })
      o.material = Array.isArray(o.material) ? next : next[0]
    })
    const bb = new Box3().setFromObject(clone)
    const size = bb.getSize(new Vector3())
    const centre = bb.getCenter(new Vector3())
    return { clone, size, centre, minY: bb.min.y }
  }, [scene, vehicle.id, ghost])
  const [length, width] = vehicle.size
  const [sx, sy, sz] = fitScale(fitted.size, length, width, height)
  return (
    <group rotation={[0, Math.PI / 2, 0]}>
      <primitive object={fitted.clone} scale={[sx, sy, sz]}
                 position={[-fitted.centre.x * sx, -fitted.minY * sy, -fitted.centre.z * sz]} />
    </group>
  )
}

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

export function Car({ vehicle, impactT, info }: { vehicle: Vehicle; impactT?: number; info?: VehicleTypeInfo }) {
  const t = useReplay((s) => s.t)
  const pose = poseAt(vehicle.track, t)
  const [length, width] = vehicle.size
  const color = DRIVER_COLOR[vehicle.id]
  const [x, , z] = toThree(pose.x, pose.y)
  const reach = 2 * pose.sigma // translucent box: +2 sigma on each side
  // In a driver's own view the camera sits inside that car; hide it, like a real dashcam frame.
  const isViewer = useReplay((s) => s.camera === (vehicle.id === 'A' ? 'driverA' : 'driverB'))
  const typeId = normalizeType(vehicle.type)
  const hasModel = vehicleLook(vehicle, 0).shape === 'model'
  useEffect(() => { if (!hasModel) warnMissingModel(typeId) }, [hasModel, typeId])
  if (isViewer) return null
  const height = info?.height_m ?? 1.5
  // Not visible (T-01): before it is first seen, or in a long gap, the vehicle is a faint ghost of its own shape on a
  // lane-following prior, labelled as such; never drawn as if it were measured.
  const look = vehicleLook(vehicle, t, impactT)
  const ghost = look.ghost
  const fallback = <Silhouette vehicle={vehicle} typeId={typeId} height={height} ghost={ghost} />
  const seenAt = firstSeen(vehicle.track)
  const pre = impactT !== undefined ? preImpactReading(vehicle.track, impactT) : null
  // The camera car is always in the video; what can be missing is the measurement of its own motion.
  const unseen = vehicle.id === 'A' ? 'own motion not measured' : 'not visible'
  const seenWord = vehicle.id === 'A' ? 'measured from' : 'first seen at'

  return (
    <group position={[x, 0, z]} rotation={[0, pose.heading, 0]} name={`car-${vehicle.id}`}>
      <group name={ghost ? `ghost-${vehicle.id}` : `body-${vehicle.id}`}>
        {look.shape === 'model' ? (
          <ModelBoundary fallback={fallback} typeId={typeId} url={look.url}>
            <Suspense fallback={fallback}>
              <GltfModel vehicle={vehicle} url={look.url} height={height} ghost={ghost} />
            </Suspense>
          </ModelBoundary>
        ) : fallback}
      </group>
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

