import { useFrame } from '@react-three/fiber'
import { useRef } from 'react'
import type { Mesh } from 'three'
import { toThree } from '../lib/track'
import { useReplay } from '../store'
import type { Impact } from '../types'

export function ImpactMarker({ impact }: { impact: Impact }) {
  const visible = useReplay((s) => s.t >= impact.t)
  const ring = useRef<Mesh>(null)
  useFrame(({ clock }) => {
    if (ring.current) ring.current.scale.setScalar(1 + 0.25 * Math.sin(clock.elapsedTime * 6))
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
