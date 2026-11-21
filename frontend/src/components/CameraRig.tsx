import { OrbitControls } from '@react-three/drei'
import { useFrame, useThree } from '@react-three/fiber'
import { useEffect } from 'react'
import { MathUtils, Vector3 } from 'three'
import { poseAt, toThree } from '../lib/track'
import { useReplay } from '../store'
import type { Vehicle } from '../types'

const target = new Vector3()
const look = new Vector3()

/** Drives the camera for the three fixed modes; hands control to OrbitControls in Orbit mode. */
export function CameraRig({ vehicles }: { vehicles: Vehicle[] }) {
  const mode = useReplay((s) => s.camera)
  const camera = useThree((s) => s.camera)

  useEffect(() => {
    if (mode === 'orbit') {
      camera.up.set(0, 1, 0)
      camera.position.set(38, 30, 38)
      camera.lookAt(0, 0, 0)
    }
  }, [mode, camera])

  useFrame((_, dt) => {
    if (mode === 'orbit') return
    const t = useReplay.getState().t
    if (mode === 'top') {
      const poses = vehicles.map((v) => poseAt(v.track, t))
      const cx = poses.reduce((a, p) => a + p.x, 0) / poses.length
      const cy = poses.reduce((a, p) => a + p.y, 0) / poses.length
      const spread = Math.max(...poses.map((p) => Math.hypot(p.x - cx, p.y - cy)))
      const height = Math.max(42, spread * 2.4 + 20)
      target.set(...toThree(cx, cy, height))
      const k = 1 - Math.exp(-dt * 5)
      camera.up.set(0, 0, -1) // north is up the screen
      camera.position.lerp(target, MathUtils.clamp(k, 0, 1))
      camera.lookAt(camera.position.x, 0, camera.position.z)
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

  return mode === 'orbit' ? <OrbitControls makeDefault target={[0, 0, 0]} maxPolarAngle={Math.PI / 2.05} /> : null
}
