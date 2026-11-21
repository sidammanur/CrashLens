import { Canvas } from '@react-three/fiber'
import { CAMERA_MODES } from './cameraModes'
import { useReplay } from '../store'
import type { Scene } from '../types'
import { CameraRig } from './CameraRig'
import { Car } from './Car'
import { ImpactMarker } from './ImpactMarker'
import { Road } from './Road'
import { Signal } from './Signal'
import { Trail } from './Trails'

export function ReplayCanvas({ scene }: { scene: Scene }) {
  const camera = useReplay((s) => s.camera)
  const setCamera = useReplay((s) => s.setCamera)
  return (
    <div className="relative h-[420px] w-full overflow-hidden rounded-lg border border-slate-800 bg-slate-900 lg:h-[520px]">
      <Canvas
        shadows
        camera={{ position: [0, 60, 0], fov: 50, near: 0.1, far: 800 }}
        aria-label="3D replay of the collision"
      >
        <color attach="background" args={['#0b1118']} />
        <ambientLight intensity={0.8} />
        <directionalLight position={[30, 60, 20]} intensity={1.6} castShadow />
        <Road road={scene.road} />
        {scene.signals.map((s) => (
          <Signal
            key={s.id}
            signal={s}
            approachHeading={scene.vehicles.find((v) => v.id === s.faces)?.track[0]?.heading ?? Math.PI / 2}
          />
        ))}
        {scene.vehicles.map((v) => (
          <Trail key={`trail-${v.id}`} vehicle={v} />
        ))}
        {scene.vehicles.map((v) => (
          <Car key={v.id} vehicle={v} />
        ))}
        <ImpactMarker impact={scene.impact} />
        <CameraRig vehicles={scene.vehicles} />
      </Canvas>
      <div
        role="radiogroup"
        aria-label="Camera"
        className="absolute left-3 top-3 flex overflow-hidden rounded-md border border-slate-700 bg-slate-950/80 text-xs backdrop-blur"
      >
        {CAMERA_MODES.map((m) => (
          <button
            key={m.id}
            role="radio"
            aria-checked={camera === m.id}
            onClick={() => setCamera(m.id)}
            className={`px-3 py-1.5 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400 ${
              camera === m.id ? 'bg-slate-100 text-slate-900' : 'text-slate-300 hover:bg-slate-800'
            }`}
          >
            {m.label}
          </button>
        ))}
      </div>
    </div>
  )
}
