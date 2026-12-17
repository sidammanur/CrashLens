import { Line } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useRef } from 'react'
import type { Mesh } from 'three'
import { toThree } from '../lib/track'
import { useReplay } from '../store'
import type { Gap } from '../lib/impactGap'
import type { Impact } from '../types'

const reduceMotion = () => typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

export function ImpactMarker({ impact }: { impact: Impact }) {
  const visible = useReplay((s) => s.t >= impact.t)
  const ring = useRef<Mesh>(null)
  useFrame(({ clock }) => {
    if (ring.current && !reduceMotion()) ring.current.scale.setScalar(1 + 0.25 * Math.sin(clock.elapsedTime * 6))
  })
  if (!visible) return null
  const [x, , z] = toThree(impact.pos[0], impact.pos[1])
  return (
    <group position={[x, 0, z]} name="impact-marker">
      <mesh ref={ring} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.15, 0]}>
        <ringGeometry args={[1.6, 2.2, 40]} />
        <meshBasicMaterial color="#fbbf24" transparent opacity={0.9} />
      </mesh>
      <mesh position={[0, 1.2, 0]}>
        <octahedronGeometry args={[0.7]} />
        <meshStandardMaterial color="#fbbf24" emissive="#f59e0b" emissiveIntensity={1.4} />
      </mesh>
    </group>
  )
}

/** Footprints still apart at the impact time (over GAP_MARKER_M): a dashed line between their closest points, shown
 * from just before the impact, so the disagreement in the measured positions is visible, not hidden. */
export function GapMarker({ gap, impactT }: { gap: Gap; impactT: number }) {
  const visible = useReplay((s) => s.t >= impactT - 0.5)
  if (!visible) return null
  const a = toThree(gap.from[0], gap.from[1])
  const b = toThree(gap.to[0], gap.to[1])
  return (
    <group name="impact-gap">
      <Line points={[[a[0], 0.2, a[2]], [b[0], 0.2, b[2]]]} color="#8a5a00" lineWidth={3} dashed dashSize={0.5} gapSize={0.3} />
      {[a, b].map((p, k) => (
        <mesh key={k} position={[p[0], 0.2, p[2]]}>
          <sphereGeometry args={[0.25, 16, 12]} />
          <meshBasicMaterial color="#8a5a00" />
        </mesh>
      ))}
    </group>
  )
}
