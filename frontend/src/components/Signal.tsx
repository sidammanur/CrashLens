import { signalStateAt, signalYaw, toThree } from '../lib/track'
import { useReplay } from '../store'
import type { Signal as SignalSpec, SignalState } from '../types'

const LAMPS: { key: 'red' | 'yellow' | 'green'; y: number; on: string; off: string }[] = [
  { key: 'red', y: 4.9, on: '#ff3b30', off: '#3a1210' },
  { key: 'yellow', y: 4.4, on: '#ffcc00', off: '#38300a' },
  { key: 'green', y: 3.9, on: '#34d399', off: '#0d2a1f' },
]

function lit(state: SignalState, key: 'red' | 'yellow' | 'green'): boolean {
  return state === key || (state === 'green_arrow' && key === 'green')
}

/** Signal facing the driver it controls; `approachHeading` is that driver's heading (atan2, radians). */
export function Signal({ signal, approachHeading }: { signal: SignalSpec; approachHeading: number }) {
  const t = useReplay((s) => s.t)
  const state = signalStateAt(signal.states, t)
  const [x, , z] = toThree(signal.pos[0], signal.pos[1])
  return (
    <group position={[x, 0, z]} rotation={[0, signalYaw(approachHeading), 0]} name={`signal-${signal.id}`}>
      <mesh position={[0, 2.5, 0]}>
        <cylinderGeometry args={[0.12, 0.12, 5, 10]} />
        <meshStandardMaterial color="#4b5563" />
      </mesh>
      <mesh position={[0, 4.4, 0]}>
        <boxGeometry args={[0.6, 1.6, 0.5]} />
        <meshStandardMaterial color="#111318" />
      </mesh>
      {LAMPS.map((l) => {
        const on = lit(state, l.key)
        return (
          <mesh key={l.key} position={[0, l.y, 0.27]}>
            <sphereGeometry args={[0.18, 16, 12]} />
            <meshStandardMaterial
              color={on ? l.on : l.off}
              emissive={on ? l.on : '#000000'}
              emissiveIntensity={on ? 1.6 : 0}
            />
          </mesh>
        )
      })}
    </group>
  )
}
