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
import { Trail, TrailLegend } from './Trails'
import { normalizeType, useVehicleTypes } from '../lib/vehicleTypes'

const STATE_LABEL: Record<SignalState, string> = {
  red: 'RED', yellow: 'YELLOW', green: 'GREEN', green_arrow: 'GREEN ARROW', unknown: 'NOT SEEN YET',
}

/** Who had which light right now, in words: legible in every camera view, including inside a car. */
function SignalHud({ scene, inferred }: { scene: Scene; inferred: string[] }) {
  const t = useReplay((s) => s.t)
  if (scene.signals.length === 0) return null
  return (
    <div aria-label="Traffic signals" className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
      {scene.signals.map((sig) => {
        const st = signalStateAt(sig.states, t)
        return (
          <p key={sig.id} className="flex items-center gap-1.5" data-testid={`hud-${sig.faces}`}>
            <span className="inline-block h-3 w-3 rounded-full" style={{ background: STATE_COLOR[st] }} aria-hidden="true" />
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
  const types = useVehicleTypes()
  return (
    <div className="overflow-hidden rounded-lg border border-slate-800 bg-slate-900">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-3 py-2">
        <div
          role="radiogroup"
          aria-label="Camera"
          className="flex overflow-hidden rounded-md border border-slate-700 bg-slate-950 text-xs"
        >
          {CAMERA_MODES.map((m) => (
            <button
              key={m.id}
              role="radio"
              aria-checked={camera === m.id}
              onClick={() => setCamera(m.id)}
              className={`px-3 py-1.5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400 ${
                camera === m.id ? 'bg-slate-100 text-slate-900' : 'text-slate-300 hover:bg-slate-800'
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
        <SignalHud scene={scene} inferred={inferred} />
      </div>
      <div className="relative h-[400px] w-full lg:h-[480px]">
        <Canvas
          shadows
          camera={{ position: [0, 60, 0], fov: 50, near: 0.1, far: 800 }}
          aria-label="3D replay of the collision"
        >
          <color attach="background" args={['#dcdfd8']} />
          <ambientLight intensity={1.0} />
          <directionalLight position={[30, 60, 20]} intensity={1.6} castShadow />
          <Road road={scene.road} vehicles={scene.vehicles} />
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
            <Car key={v.id} vehicle={v} impactT={scene.impact.t} info={types.find((t) => t.id === normalizeType(v.type))} />
          ))}
          <ImpactMarker impact={scene.impact} />
          <CameraRig vehicles={scene.vehicles} />
        </Canvas>
        {scene.vehicles.some((v) => v.track.some((p) => p.kind)) && <TrailLegend />}
      </div>
    </div>
  )
}
