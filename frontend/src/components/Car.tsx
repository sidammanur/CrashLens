import { Html } from '@react-three/drei'
import { mph } from '../lib/format'
import { poseAt, toThree } from '../lib/track'
import { useReplay } from '../store'
import type { Vehicle } from '../types'

export const DRIVER_COLOR = { A: '#3b82f6', B: '#ef4444' } as const

export function Car({ vehicle }: { vehicle: Vehicle }) {
  const t = useReplay((s) => s.t)
  const pose = poseAt(vehicle.track, t)
  const [length, width] = vehicle.size
  const color = DRIVER_COLOR[vehicle.id]
  const [x, , z] = toThree(pose.x, pose.y)
  const bodyH = 0.75
  const reach = 2 * pose.sigma // translucent box: +2 sigma on each side
  // In a driver's own view the camera sits inside that car; hide it, like a real dashcam frame.
  const isViewer = useReplay((s) => s.camera === (vehicle.id === 'A' ? 'driverA' : 'driverB'))
  if (isViewer) return null

  return (
      <group position={[x, 0, z]} rotation={[0, pose.heading, 0]} name={`car-${vehicle.id}`}>
        <mesh position={[0, 0.35 + bodyH / 2, 0]} castShadow>
          <boxGeometry args={[length, bodyH, width]} />
          <meshStandardMaterial color={color} roughness={0.55} />
        </mesh>
        <mesh position={[-length * 0.08, 0.35 + bodyH + 0.3, 0]} castShadow>
          <boxGeometry args={[length * 0.5, 0.6, width * 0.86]} />
          <meshStandardMaterial color="#cbd5e1" roughness={0.3} />
        </mesh>
        {/* uncertainty: the rectangle the car could really occupy */}
        <mesh position={[0, 0.06, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[length + 2 * reach, width + 2 * reach]} />
          <meshBasicMaterial color={color} transparent opacity={0.14} depthWrite={false} />
        </mesh>
        <Html position={[0, 3.2, 0]} center zIndexRange={[10, 0]} style={{ pointerEvents: 'none' }}>
          <div
            className="whitespace-nowrap rounded-sm px-1.5 py-0.5 font-mono text-[11px] font-semibold text-white shadow"
            style={{ background: color }}
          >
            {vehicle.id} · {mph(pose.speed)} mph
          </div>
        </Html>
      </group>
  )
}
