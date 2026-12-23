import { Line } from '@react-three/drei'
import { useMemo } from 'react'
import { toThree } from '../../lib/track'
import type { TruthOverlay, ViewerMode } from '../../lib/viewer'
import { useReplay } from '../../store'
import type { Scene } from '../../types'
import { ReplayCanvas } from '../ReplayCanvas'

/** B's true path (from the render's truth.json), placed around the reconstruction by A: a thin dashed ghost line,
 * and a ring where B truly was at the current moment. */
export function TruthGhost({ truth }: { truth: TruthOverlay }) {
  const t = useReplay((s) => s.t)
  const pts = useMemo(() => truth.paths.B.map(([, x, y]) => toThree(x, y, 0.15)), [truth])
  const now = useMemo(() => {
    const path = truth.paths.B
    if (path.length === 0) return null
    let best = path[0]
    for (const p of path) if (Math.abs(p[0] - t) < Math.abs(best[0] - t)) best = p
    return Math.abs(best[0] - t) <= 0.1 ? best : null
  }, [truth, t])
  if (pts.length < 2) return null
  return (
    <group>
      <Line points={pts} color="#f8fafc" lineWidth={1.5} dashed dashSize={0.9} gapSize={0.6} transparent opacity={0.9} />
      {now && (
        <mesh position={toThree(now[1], now[2], 0.2)} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[1.1, 1.35, 40]} />
          <meshBasicMaterial color="#f8fafc" transparent opacity={0.95} />
        </mesh>
      )}
    </group>
  )
}

/** The viewer's 3D part, loaded only when a mode needs it. */
export default function ViewerReplay({ scene, mode, truth }: { scene: Scene; mode: ViewerMode; truth: TruthOverlay | null }) {
  return <ReplayCanvas scene={scene} compact extras={mode === 'truth' && truth ? <TruthGhost truth={truth} /> : null} />
}
