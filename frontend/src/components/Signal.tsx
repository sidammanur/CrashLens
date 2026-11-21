import { signalStateAt, signalYaw, toThree } from '../lib/track'
import { useReplay } from '../store'
import { STATE_COLOR } from '../lib/signals'
import type { Road, Signal as SignalSpec, SignalState } from '../types'
const LAMPS: { key: 'red' | 'yellow' | 'green'; dy: number; off: string }[] = [
  { key: 'red', dy: 0.5, off: '#3a1210' },
  { key: 'yellow', dy: 0, off: '#38300a' },
  { key: 'green', dy: -0.5, off: '#0d2a1f' },
]

function lit(state: SignalState, key: 'red' | 'yellow' | 'green'): boolean {
  return state === key || (state === 'green_arrow' && key === 'green')
}

/** One signal head: housing, yellow-bordered backplate, three lamps; the lit one glows (visible from above too). */
function Head({ state }: { state: SignalState }) {
  return (
    <group>
      <mesh position={[0, 0, -0.18]}>
        <boxGeometry args={[1.05, 1.95, 0.04]} />
        <meshStandardMaterial color="#facc15" />
      </mesh>
      <mesh position={[0, 0, -0.15]}>
        <boxGeometry args={[0.95, 1.85, 0.05]} />
        <meshStandardMaterial color="#0b0c0e" />
      </mesh>
      <mesh>
        <boxGeometry args={[0.6, 1.6, 0.45]} />
        <meshStandardMaterial color="#15171b" />
      </mesh>
      {LAMPS.map((l) => {
        const on = lit(state, l.key)
        return (
          <group key={l.key} position={[0, l.dy, 0.24]}>
            <mesh>
              <sphereGeometry args={[0.21, 18, 12]} />
              <meshStandardMaterial color={on ? STATE_COLOR[l.key] : l.off} emissive={on ? STATE_COLOR[l.key] : '#000'}
                                    emissiveIntensity={on ? 2.6 : 0} toneMapped={!on} />
            </mesh>
            {on && (
              <mesh>
                <sphereGeometry args={[0.55, 16, 12]} />
                <meshBasicMaterial color={STATE_COLOR[l.key]} transparent opacity={0.22} depthWrite={false} />
              </mesh>
            )}
          </group>
        )
      })}
    </group>
  )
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
      <group position={[x, 3.4, z]} rotation={[0, yaw, 0]} scale={0.8}><Head state={state} /></group>
      <mesh position={[gx, 0.05, gz]} rotation={[-Math.PI / 2, 0, approachHeading - Math.PI / 2]}>
        <planeGeometry args={[half * 0.92, 1.6]} />
        <meshBasicMaterial color={STATE_COLOR[state]} transparent opacity={state === 'unknown' ? 0.25 : 0.55} depthWrite={false} />
      </mesh>
    </group>
  )
}

/** Octagonal stop sign facing a driver with approach heading `approachHeading`. */
export function StopSign({ pos, approachHeading }: { pos: [number, number]; approachHeading: number }) {
  const [x, , z] = toThree(pos[0], pos[1])
  return (
    <group position={[x, 0, z]} rotation={[0, signalYaw(approachHeading), 0]}>
      <mesh position={[0, 1.2, 0]}>
        <cylinderGeometry args={[0.04, 0.04, 2.4, 8]} />
        <meshStandardMaterial color="#9ca3af" />
      </mesh>
      <mesh position={[0, 2.5, 0.05]} rotation={[Math.PI / 2, 0, Math.PI / 8]}>
        <cylinderGeometry args={[0.42, 0.42, 0.04, 8]} />
        <meshStandardMaterial color="#c8102e" emissive="#c8102e" emissiveIntensity={0.25} />
      </mesh>
    </group>
  )
}
