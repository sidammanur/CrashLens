import { crossingMarks } from '../lib/road'
import { Environment, PerformanceMonitor, SoftShadows } from '@react-three/drei'
import { Canvas } from '@react-three/fiber'
import { EffectComposer, N8AO, SMAA } from '@react-three/postprocessing'
import { Suspense, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { ACESFilmicToneMapping } from 'three'
import { useReplay } from '../store'
import type { Scene, SignalState } from '../types'
import { CameraRig } from './CameraRig'
import { Car } from './Car'
import { GapMarker, ImpactMarker } from './ImpactMarker'
import { impactGap } from '../lib/impactGap'
import { Road, type RoadTone } from './Road'
import { Signal, StopSign } from './Signal'
import { seenHudSignals, STATE_COLOR, STATE_TEXT } from '../lib/signals'
import { Trail, TrailLegend } from './Trails'
import { Others } from './Others'
import { CameraTabs } from './CameraTabs'
import { LabelProjector, type LabelEls, VehicleLabelOverlay } from './VehicleLabels'
import { normalizeType, useVehicleTypes } from '../lib/vehicleTypes'
import { asset } from '../lib/asset'

const STATE_LABEL: Record<SignalState, string> = {
  red: 'Red', yellow: 'Yellow', green: 'Green', green_arrow: 'Green arrow', unknown: 'Not seen yet',
}

/** Who had which light right now, in words: legible in every camera view, including inside a car. */
function SignalHud({ scene, inferred, boxed = false }: { scene: Scene; inferred: string[]; boxed?: boolean }) {
  const t = useReplay((s) => s.t)
  const rows = seenHudSignals(scene.signals, inferred, t)
  if (rows.length === 0) return null
  return (
    <div aria-label="Traffic signals" className={`t-small flex flex-wrap items-center gap-x-4 gap-y-1 font-sans ${
      boxed ? 'pointer-events-none absolute right-3 top-16 rounded bg-panel px-3 py-2 font-sans' : ''}`}>
      {rows.map((r) => (
        <p key={r.id} className="flex items-center gap-2" data-testid={`hud-${r.faces}`}>
          <span className="inline-block h-3 w-3 rounded-full" style={{ background: STATE_COLOR[r.state] }} aria-hidden="true" />
          <span className="text-ink">{r.faces}&apos;s light</span>
          <span className="t-label" style={{ color: STATE_TEXT[r.state] }}>{STATE_LABEL[r.state]}</span>
          {r.inferred && <span className="text-ink2">(inferred)</span>}
        </p>
      ))}
    </div>
  )
}

function stopSigns(scene: Scene): { pos: [number, number]; heading: number }[] {
  if (scene.road.template !== 'intersection_stop_4way') return []
  const half = scene.road.lanes_per_dir * scene.road.lane_width_m
  const off = crossingMarks(scene.road).stop // beside the drawn stop line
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
const HDRI = asset('/hdri/kloofendal_48d_partly_cloudy_puresky_1k.hdr') // Poly Haven, CC0 (public/models/LICENSES.md)

/** drei's SoftShadows patches three.js's shared shader code; a second canvas patching it again (the landing has two
 * viewers) duplicates functions and the shaders fail to compile. Only one mounted canvas owns it at a time. */
let softShadowsOwned = false
function useSoftShadowsOwner(): boolean {
  const [own] = useState(() => { if (softShadowsOwned) return false; softShadowsOwned = true; return true })
  useEffect(() => () => { if (own) softShadowsOwned = false }, [own])
  return own
}

/** Quality from the device's own frame rate: high = soft shadows, ambient occlusion, 2x pixel ratio; low = none of
 * them (weak GPUs, phones). PerformanceMonitor steps down when the frame rate stays low. */
type Quality = 'high' | 'low'
const initialQuality = (): Quality =>
  typeof navigator !== 'undefined' && (navigator.hardwareConcurrency ?? 8) <= 4 ? 'low' : 'high'

/** `compact`: fills its parent (the sample viewer's frame) without the camera tabs, the gap note and the legend row;
 * the signal states stay on screen as an overlay. `extras`: more 3D content (the viewer's ground-truth ghost path). */
export function ReplayCanvas({ scene, inferred = [], brakeOnset = {}, compact = false, extras, tone = 'dark', hud = true }: {
  scene: Scene; inferred?: string[]; brakeOnset?: Partial<Record<'A' | 'B', number>>; compact?: boolean; extras?: ReactNode
  tone?: RoadTone; hud?: boolean // hud: false when the viewer shows the lights below the video instead
}) {
  const sky = tone === 'asphalt' ? '#2C2F32' : tone === 'dark' ? '#0B0C0B' : SKY
  const types = useVehicleTypes()
  const [quality, setQuality] = useState<Quality>(initialQuality)
  const high = quality === 'high'
  const softShadows = useSoftShadowsOwner()
  const a = scene.vehicles.find((v) => v.id === 'A')
  const labelEls = useRef<LabelEls>({})
  const gap = useMemo(() => impactGap(scene.vehicles, scene.impact.t), [scene])
  const heights = Object.fromEntries(scene.vehicles.map((v) => [v.id, types.find((x) => x.id === normalizeType(v.type))?.height_m ?? 1.5]))
  return (
    <div className={`overflow-hidden bg-panel text-ink ${compact ? 'h-full' : ''}`}>
      {gap && !compact && (
        <p role="note" data-testid="impact-gap" className="bg-panel px-4 py-2 text-xs text-accent-text">
          At the impact the two footprints are still <span className="font-mono">{gap.distance.toFixed(1)} m</span> apart (dashed line):
          the measured positions disagree by about that much.
        </p>
      )}
      <div className={`relative w-full ${compact ? 'h-full' : 'h-[460px] lg:h-[540px]'}`}>
        <Canvas
          shadows
          dpr={high ? [1, 2] : 1}
          gl={{ antialias: !high, toneMapping: ACESFilmicToneMapping, toneMappingExposure: 1.05 }}
          camera={{ position: [0, 60, 0], fov: 50, near: 0.1, far: 1200 }}
          role="img"
          aria-label="3D replay of the collision"
        >
          <PerformanceMonitor onDecline={() => setQuality('low')} flipflops={2} />
          <color attach="background" args={[sky]} />
          <fog attach="fog" args={[sky, 140, 520]} />
          <Suspense fallback={null}>
            <Environment files={HDRI} environmentIntensity={0.55} />
          </Suspense>
          {high && softShadows && <SoftShadows size={22} samples={10} focus={0.5} />}
          <hemisphereLight args={['#f4f7fb', '#9aa3ad', 0.35]} />
          <directionalLight position={[40, 70, 25]} intensity={2.1} castShadow={high}
                            shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004}
                            shadow-camera-left={-70} shadow-camera-right={70} shadow-camera-top={70} shadow-camera-bottom={-70}
                            shadow-camera-near={1} shadow-camera-far={220} />
          <directionalLight position={[-30, 25, -40]} intensity={0.45} />
          <Road road={scene.road} vehicles={scene.vehicles} tone={tone} />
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
          {gap && <GapMarker gap={gap} impactT={scene.impact.t} />}
          {extras}
          <CameraRig vehicles={scene.vehicles} />
          <LabelProjector vehicles={scene.vehicles} heights={heights} els={labelEls} />
          {high && (
            <EffectComposer multisampling={0}>
              <N8AO aoRadius={1.6} intensity={1.6} distanceFalloff={1.2} halfRes />
              <SMAA />
            </EffectComposer>
          )}
        </Canvas>
        {!compact && <VehicleLabelOverlay vehicles={scene.vehicles} impactT={scene.impact.t} els={labelEls} />}
        {!compact && (
          <div className="pointer-events-none absolute inset-x-4 top-4 flex justify-center">
            <CameraTabs className="pointer-events-auto min-w-0" />
          </div>
        )}
        {compact && hud && scene.signals.length > 0 && (
          <SignalHud scene={scene} inferred={inferred} boxed />
        )}
        {!compact && <a href="?page=how-it-works"
           className="absolute bottom-4 left-4 rounded-full bg-panel/80 px-3 py-1 text-xs text-white backdrop-blur hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-white">
          How the reconstruction is made
        </a>}
      </div>
      {!compact && (
        <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-2 border-t border-line2 px-4 py-3">
          <SignalHud scene={scene} inferred={inferred} />
          {scene.vehicles.some((v) => v.track.some((p) => p.kind)) && <TrailLegend />}
        </div>
      )}
    </div>
  )
}
