import { Canvas } from '@react-three/fiber'
import { CAMERA_MODES } from './cameraModes'
import { useReplay } from '../store'
import type { Scene, SignalState } from '../types'
import { CameraRig } from './CameraRig'
import { Car } from './Car'
import { ImpactMarker } from './ImpactMarker'
import { Road } from './Road'
import { Signal, StopSign } from './Signal'
import { STATE_COLOR } from '../lib/signals'
import { signalStateAt } from '../lib/track'
import { Trail } from './Trails'

const STATE_LABEL: Record<SignalState, string> = {
  red: 'RED', yellow: 'YELLOW', green: 'GREEN', green_arrow: 'GREEN ARROW', unknown: 'UNKNOWN',
}

/** Who had which light right now, in words: legible in every camera view, including inside a car. */
function SignalHud({ scene, inferred }: { scene: Scene; inferred: string[] }) {
  const t = useReplay((s) => s.t)
  if (scene.signals.length === 0) return null
  return (
    <div aria-label="Traffic signals" className="absolute right-3 top-3 space-y-1 rounded-md border border-slate-700 bg-slate-950/85 p-2 text-xs backdrop-blur">
      {scene.signals.map((sig) => {
        const st = signalStateAt(sig.states, t)
        return (
          <p key={sig.id} className="flex items-center gap-2" data-testid={`hud-${sig.faces}`}>
            <span className="inline-block h-3 w-3 rounded-full" style={{ background: STATE_COLOR[st], boxShadow: st === 'unknown' ? 'none' : `0 0 8px ${STATE_COLOR[st]}` }} aria-hidden="true" />
            <span className="text-slate-300">{sig.faces}&apos;s light</span>
            <span className="font-mono font-semibold" style={{ color: STATE_COLOR[st] }}>{STATE_LABEL[st]}</span>
            {inferred.includes(sig.id) && <span className="text-slate-500">(inferred)</span>}
          </p>
        )
      })}
    </div>
  )
}

function stopSigns(scene: Scene): { pos: [number, number]; heading: number }[] {
  if (scene.road.template !== 'intersection_stop_4way') return []
  const half = scene.road.lanes_per_dir * scene.road.lane_width_m
  const off = scene.road.stop_line_offset_m
  const d = half + 1.0
  return [
    { pos: [d, -off], heading: Math.PI / 2 },
    { pos: [-d, off], heading: -Math.PI / 2 },
    { pos: [-off, -d], heading: 0 },
    { pos: [off, d], heading: Math.PI },
  ]
}

export function ReplayCanvas({ scene, inferred = [] }: { scene: Scene; inferred?: string[] }) {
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
            road={scene.road}
          />
        ))}
        {stopSigns(scene).map((ss) => (
          <StopSign key={`${ss.pos[0]}-${ss.pos[1]}`} pos={ss.pos} approachHeading={ss.heading} />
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
      <SignalHud scene={scene} inferred={inferred} />
    </div>
  )
}
