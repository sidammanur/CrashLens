import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useLayoutEffect, useMemo } from 'react'
import { Box3, Color, type Material, Mesh, MeshStandardMaterial, type Object3D, Quaternion, Vector3 } from 'three'
import { wheelAngle } from '../lib/replay3d'
import { useReplayApi } from '../store'
import type { TrackSample } from '../types'
import { fitScale } from '../lib/vehicleModel'

const BRAKE_ON = new Color('#ff2a1f')
const BLACK = new Color(0, 0, 0)
const AXLE = new Vector3(1, 0, 0) // wheels spin about the model's across-the-vehicle axis
const spin = new Quaternion()

interface Fitted {
  root: Object3D
  size: Vector3
  centre: Vector3
  minY: number
  wheels: { node: Object3D; q0: Quaternion; radius: number }[]
  mats: MeshStandardMaterial[]
}

/** Clone a model with its own materials, so each vehicle can be tinted, lit and faded on its own. Wheel nodes
 * (named wheel_*) are found once, with their rest rotation and radius. */
function useFitted(url: string): Fitted {
  const { scene } = useGLTF(url)
  return useMemo(() => {
    const root = scene.clone(true)
    const mats: MeshStandardMaterial[] = []
    root.traverse((o) => {
      if (!(o instanceof Mesh)) return
      const list = (Array.isArray(o.material) ? o.material : [o.material]) as Material[]
      const next = list.map((m) => {
        if (!(m instanceof MeshStandardMaterial)) return m
        const c = m.clone()
        mats.push(c)
        return c
      })
      o.material = Array.isArray(o.material) ? next : next[0]
    })
    const bb = new Box3().setFromObject(root)
    const wheels: Fitted['wheels'] = []
    root.traverse((o) => {
      if (!/^wheel_/.test(o.name) || o.parent?.name.startsWith('wheel_')) return
      const wb = new Box3().setFromObject(o)
      wheels.push({ node: o, q0: o.quaternion.clone(), radius: (wb.max.y - wb.min.y) / 2 })
    })
    return { root, size: bb.getSize(new Vector3()), centre: bb.getCenter(new Vector3()), minY: bb.min.y, wheels, mats }
  }, [scene])
}

export interface VehicleModelProps {
  url: string
  /** footprint length and width, and height, in metres (the case's measured or type size) */
  length: number
  width: number
  height: number
  paint: string
  /** 1 = solid; below 1 the whole model is translucent (a ghost, or another road user fading out) */
  opacity?: number
  brake?: boolean
  /** the track the wheels roll along (wheel rotation follows distance travelled) */
  track?: readonly TrackSample[]
  castShadow?: boolean
}

/** A model fitted to a footprint (front along the scene's +X), tinted, with rolling wheels and brake lights. */
export function VehicleModel({ url, length, width, height, paint, opacity = 1, brake = false, track, castShadow = true }: VehicleModelProps) {
  const replay = useReplayApi()
  const f = useFitted(url)
  const [sx, sy, sz] = fitScale(f.size, length, width, height)

  useLayoutEffect(() => {
    const solid = opacity >= 0.99
    for (const m of f.mats) {
      if (m.name === 'paint') m.color.set(paint)
      if (m.name === 'lamp_brake') {
        m.emissive.copy(brake ? BRAKE_ON : BLACK)
        m.emissiveIntensity = brake ? 2.5 : 0
        m.toneMapped = !brake
      }
      m.transparent = !solid
      m.opacity = opacity
      m.depthWrite = solid
    }
    f.root.traverse((o) => { if (o instanceof Mesh) o.castShadow = castShadow && solid })
  }, [f, paint, opacity, brake, castShadow])

  useFrame(() => {
    if (!track || f.wheels.length === 0) return
    const t = replay.getState().t
    for (const w of f.wheels) {
      const angle = wheelAngle(track, t, w.radius * sy)
      w.node.quaternion.copy(spin.setFromAxisAngle(AXLE, angle)).multiply(w.q0)
    }
  })

  return (
    <group rotation={[0, Math.PI / 2, 0]}>
      <primitive object={f.root} scale={[sx, sy, sz]} position={[-f.centre.x * sx, -f.minY * sy, -f.centre.z * sz]} />
    </group>
  )
}
