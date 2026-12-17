import { signalStateAt, signalYaw, toThree } from '../lib/track'
import { useReplay } from '../store'
import { STATE_COLOR } from '../lib/signals'
import type { Road, Signal as SignalSpec, SignalState } from '../types'
import { useGLTF } from '@react-three/drei'
import { useLayoutEffect, useMemo } from 'react'
import { Color, Mesh, MeshStandardMaterial } from 'three'
import { sceneModelUrl } from '../config/vehicleModels'
import { lensLit, type LensName } from '../lib/replay3d'
const LENS_COLOR: Record<LensName, string> = {
  lens_red: STATE_COLOR.red, lens_yellow: STATE_COLOR.yellow, lens_green: STATE_COLOR.green, lens_arrow: STATE_COLOR.green_arrow,
}
const OFF = new Color(0, 0, 0)

/** One signal head (model: three lenses and a green arrow); the lens for the measured state glows. */
function Head({ state }: { state: SignalState }) {
  const { scene } = useGLTF(sceneModelUrl('signal_head'))
  const head = useMemo(() => {
    const root = scene.clone(true)
    const lenses: { mat: MeshStandardMaterial; lens: LensName }[] = []
    root.traverse((o) => {
      if (!(o instanceof Mesh) || !(o.material instanceof MeshStandardMaterial)) return
      const m = o.material.clone()
      o.material = m
      if (m.name in LENS_COLOR) lenses.push({ mat: m, lens: m.name as LensName })
    })
    return { root, lenses }
  }, [scene])
  useLayoutEffect(() => {
    for (const { mat, lens } of head.lenses) {
      const on = lensLit(state, lens)
      mat.emissive.copy(on ? new Color(LENS_COLOR[lens]) : OFF)
      mat.emissiveIntensity = on ? 4 : 0
      mat.toneMapped = !on
    }
  }, [head, state])
  return <primitive object={head.root} scale={1.4} position={[0, -0.9, 0]} />
}

/**
 * Mast-arm signal for the driver whose approach heading is `approachHeading`: pole at `signal.pos` (far-side
 * corner), arm over that driver's lanes, head facing the driver, plus a second head on the pole. A coloured band
 * across the controlled approach at its stop line shows the same state from the top-down camera.
 */
export function Signal({ signal, approachHeading, road }: { signal: SignalSpec; approachHeading: number; road: Road }) {
  const t = useReplay((s) => s.t)
  const state = signalStateAt(signal.states, t)
  const half = road.lanes_per_dir * road.lane_width_m
  const left: [number, number] = [-Math.sin(approachHeading), Math.cos(approachHeading)]
  const armLen = Math.min(8, Math.max(1.5, half + 1.4 - half / 2))
  const [px, py] = signal.pos
  const hx = px + left[0] * armLen
  const hy = py + left[1] * armLen
  const yaw = signalYaw(approachHeading)
  const [x, , z] = toThree(px, py)
  const [ax, , az] = toThree(hx, hy)

  // Stop-line band for this approach: across the approach lanes, just before its stop line.
  const fwd: [number, number] = [Math.cos(approachHeading), Math.sin(approachHeading)]
  const right: [number, number] = [fwd[1], -fwd[0]]
  const off = road.stop_line_offset_m
  const bx = -fwd[0] * (off + 1.2) + right[0] * (half / 2)
  const by = -fwd[1] * (off + 1.2) + right[1] * (half / 2)
  const [gx, , gz] = toThree(bx, by)

  return (
    <group name={`signal-${signal.id}`}>
      <mesh position={[x, 3.2, z]}>
        <cylinderGeometry args={[0.14, 0.16, 6.4, 12]} />
        <meshStandardMaterial color="#5b6168" metalness={0.6} roughness={0.4} />
      </mesh>
      <mesh position={[(x + ax) / 2, 6.1, (z + az) / 2]} rotation={[0, Math.atan2(-(az - z), ax - x), 0]}>
        <boxGeometry args={[armLen + 0.3, 0.16, 0.16]} />
        <meshStandardMaterial color="#5b6168" metalness={0.6} roughness={0.4} />
      </mesh>
      <group position={[ax, 5.15, az]} rotation={[0, yaw, 0]}><Head state={state} /></group>
      {/* seen from above (top-down), a mast arm alone reads as a stray stick: a disc on the head shows it is a signal,
          lit in its state colour (grey while the light was not seen) */}
      <mesh position={[ax, 6.6, az]} rotation={[-Math.PI / 2, 0, 0]} name={`signal-top-${signal.id}`}>
        <circleGeometry args={[0.75, 24]} />
        <meshBasicMaterial color={state === 'unknown' ? '#8a9099' : STATE_COLOR[state]} />
      </mesh>
      <group position={[x, 3.4, z]} rotation={[0, yaw, 0]} scale={0.8}><Head state={state} /></group>
      <mesh position={[gx, 0.05, gz]} rotation={[-Math.PI / 2, 0, approachHeading - Math.PI / 2]}>
        <planeGeometry args={[half * 0.92, 1.6]} />
        <meshBasicMaterial color={STATE_COLOR[state]} transparent opacity={state === 'unknown' ? 0.25 : 0.55} depthWrite={false} />
      </mesh>
    </group>
  )
}

/** Stop sign (model) facing a driver with approach heading `approachHeading`. */
export function StopSign({ pos, approachHeading }: { pos: [number, number]; approachHeading: number }) {
  const { scene } = useGLTF(sceneModelUrl('stop_sign'))
  const sign = useMemo(() => scene.clone(true), [scene])
  const [x, , z] = toThree(pos[0], pos[1])
  return (
    <group position={[x, 0, z]} rotation={[0, signalYaw(approachHeading), 0]}>
      <primitive object={sign} scale={1.15} />
    </group>
  )
}
