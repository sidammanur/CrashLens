import { Environment, PerformanceMonitor, SoftShadows } from '@react-three/drei'
import { Canvas } from '@react-three/fiber'
import { EffectComposer, N8AO, SMAA } from '@react-three/postprocessing'
import { Suspense, useRef, useState } from 'react'
import { ACESFilmicToneMapping } from 'three'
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
import { Others } from './Others'
import { LabelProjector, type LabelEls, VehicleLabelOverlay } from './VehicleLabels'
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

/** Design B's scene palette: a pale neutral sky and ground, so the vehicles and the measured paths carry the colour. */
const SKY = '#e8ecf0'
const HDRI = '/hdri/kloofendal_48d_partly_cloudy_puresky_1k.hdr' // Poly Haven, CC0 (public/models/LICENSES.md)

/** Quality from the device's own frame rate: high = soft shadows, ambient occlusion, 2x pixel ratio; low = none of
 * them (weak GPUs, phones). PerformanceMonitor steps down when the frame rate stays low. */
type Quality = 'high' | 'low'
const initialQuality = (): Quality =>
  typeof navigator !== 'undefined' && (navigator.hardwareConcurrency ?? 8) <= 4 ? 'low' : 'high'

export function ReplayCanvas({ scene, inferred = [], brakeOnset = {} }: {
  scene: Scene; inferred?: string[]; brakeOnset?: Partial<Record<'A' | 'B', number>>
}) {
  const camera = useReplay((s) => s.camera)
  const setCamera = useReplay((s) => s.setCamera)
  const types = useVehicleTypes()
  const [quality, setQuality] = useState<Quality>(initialQuality)
  const high = quality === 'high'
  const a = scene.vehicles.find((v) => v.id === 'A')
  const labelEls = useRef<LabelEls>({})
  const heights = Object.fromEntries(scene.vehicles.map((v) => [v.id, types.find((x) => x.id === normalizeType(v.type))?.height_m ?? 1.5]))
  return (
    <div className="overflow-hidden rounded-lg border border-slate-800 bg-slate-900 shadow-hair">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-3 py-2">
        <div
          role="radiogroup"
          aria-label="Camera"
          className="flex gap-1 rounded bg-slate-950 p-1 text-xs font-semibold"
        >
          {CAMERA_MODES.map((m) => (
            <button
              key={m.id}
              role="radio"
              aria-checked={camera === m.id}
              onClick={() => setCamera(m.id)}
              className={`rounded px-3 py-1.5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent ${
                camera === m.id ? 'bg-slate-900 text-slate-100 shadow-hair' : 'text-slate-400 hover:text-slate-100'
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
          dpr={high ? [1, 2] : 1}
          gl={{ antialias: !high, toneMapping: ACESFilmicToneMapping, toneMappingExposure: 1.05 }}
          camera={{ position: [0, 60, 0], fov: 50, near: 0.1, far: 1200 }}
          aria-label="3D replay of the collision"
        >
          <PerformanceMonitor onDecline={() => setQuality('low')} flipflops={2} />
          <color attach="background" args={[SKY]} />
          <fog attach="fog" args={[SKY, 140, 520]} />
          <Suspense fallback={null}>
            <Environment files={HDRI} environmentIntensity={0.55} />
          </Suspense>
          {high && <SoftShadows size={22} samples={10} focus={0.5} />}
          <hemisphereLight args={['#f4f7fb', '#9aa3ad', 0.35]} />
          <directionalLight position={[40, 70, 25]} intensity={2.1} castShadow={high}
                            shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004}
                            shadow-camera-left={-70} shadow-camera-right={70} shadow-camera-top={70} shadow-camera-bottom={-70}
                            shadow-camera-near={1} shadow-camera-far={220} />
          <directionalLight position={[-30, 25, -40]} intensity={0.45} />
          <Road road={scene.road} vehicles={scene.vehicles} />
          <Suspense fallback={null}>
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
          </Suspense>
          {scene.vehicles.map((v) => (
            <Trail key={`trail-${v.id}`} vehicle={v} />
          ))}
          {scene.vehicles.map((v) => (
            <Car key={v.id} vehicle={v} impactT={scene.impact.t} info={types.find((t) => t.id === normalizeType(v.type))}
                 brakeOnset={brakeOnset[v.id]} />
          ))}
          {a && scene.others && scene.others.length > 0 && <Others others={scene.others} a={a} types={types} />}
          <ImpactMarker impact={scene.impact} />
          <CameraRig vehicles={scene.vehicles} />
          <LabelProjector vehicles={scene.vehicles} heights={heights} els={labelEls} />
          {high && (
            <EffectComposer multisampling={0}>
              <N8AO aoRadius={1.6} intensity={1.6} distanceFalloff={1.2} halfRes />
              <SMAA />
            </EffectComposer>
          )}
        </Canvas>
        <VehicleLabelOverlay vehicles={scene.vehicles} impactT={scene.impact.t} els={labelEls} />
        <a href="?page=how-it-works" className="absolute right-2 top-2 rounded-md px-2 py-1 text-[11px] shadow-sm hover:underline"
           style={{ background: 'rgba(255,255,255,0.92)', color: '#3d4652' }}>
          Reconstruction, not a recording · How it works
        </a>
      </div>
      {scene.vehicles.some((v) => v.track.some((p) => p.kind)) && <TrailLegend />}
    </div>
  )
}
