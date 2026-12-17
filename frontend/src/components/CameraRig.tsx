import { OrbitControls } from '@react-three/drei'
import { useFrame, useThree } from '@react-three/fiber'
import { useEffect } from 'react'
import { MathUtils, type PerspectiveCamera, Vector3 } from 'three'
import { topFraming } from '../lib/framing'
import { poseAt, toThree } from '../lib/track'
import { smoothedHeading } from '../lib/replay3d'
import { useReplay, useReplayApi } from '../store'
import type { Vehicle } from '../types'

const target = new Vector3()
const look = new Vector3()

/** Drives the camera for the three fixed modes; hands control to OrbitControls in Orbit mode. */
export function CameraRig({ vehicles }: { vehicles: Vehicle[] }) {
  const replay = useReplayApi()
  const mode = useReplay((s) => s.camera)
  const camera = useThree((s) => s.camera)
  const size = useThree((s) => s.size)

  useEffect(() => {
    if (mode === 'orbit') {
      camera.up.set(0, 1, 0)
      camera.position.set(38, 30, 38)
      camera.lookAt(0, 0, 0)
    }
  }, [mode, camera])

  useFrame((_, dt) => {
    if (mode === 'orbit') return
    const t = replay.getState().t
    if (mode === 'top') {
      const boxes = vehicles.map((v) => { const p = poseAt(v.track, t); return { x: p.x, y: p.y, r: v.size[0] / 2 } })
      const fov = 'fov' in camera ? (camera as PerspectiveCamera).fov : 50
      const { cx, cy, height } = topFraming(boxes, fov, size.width / Math.max(1, size.height))
      target.set(...toThree(cx, cy, height))
      const k = 1 - Math.exp(-dt * 5)
      camera.up.set(0, 0, -1) // north is up the screen
      camera.position.lerp(target, MathUtils.clamp(k, 0, 1))
      camera.lookAt(camera.position.x, 0, camera.position.z)
      return
    }
    if (mode === 'chase') {
      // behind and above the camera car, looking past it: the other vehicle and the impact stay in view
      const a = vehicles.find((x) => x.id === 'A')
      if (!a) return
      const p = poseAt(a.track, t)
      const h = smoothedHeading(a.track, t)
      const k = MathUtils.clamp(1 - Math.exp(-dt * 4), 0, 1)
      // behind the car's tail by a fixed margin (a semi is 3x a sedan's length), raised with its size
      const back = a.size[0] / 2 + 8.5
      target.set(...toThree(p.x - Math.cos(h) * back, p.y - Math.sin(h) * back, 3.6 + 0.3 * a.size[0]))
      camera.up.set(0, 1, 0)
      camera.position.lerp(target, k)
      look.set(...toThree(p.x + Math.cos(h) * 14, p.y + Math.sin(h) * 14, 0.8))
      camera.lookAt(look)
      return
    }
    const v = vehicles.find((x) => x.id === (mode === 'driverA' ? 'A' : 'B'))
    if (!v) return
    const p = poseAt(v.track, t)
    camera.up.set(0, 1, 0)
    camera.position.set(...toThree(p.x, p.y, 1.2))
    look.set(...toThree(p.x + Math.cos(p.heading) * 20, p.y + Math.sin(p.heading) * 20, 1.2))
    camera.lookAt(look)
  })

  return mode === 'orbit'
    ? <OrbitControls makeDefault target={[0, 0, 0]} enableDamping dampingFactor={0.08} minDistance={8} maxDistance={180}
                     maxPolarAngle={Math.PI / 2.1} />
    : null
}
