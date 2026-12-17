import { lazy, Suspense, useEffect, useState } from 'react'
import { impactGap } from '../../lib/impactGap'
import { nearImpact, speedFromScene } from '../../lib/viewer'
import { useReplay } from '../../store'
import type { Scene } from '../../types'
import { CameraTabs } from '../CameraTabs'
import { TrailLegend } from '../Trails'
import { Segmented, Skeleton } from '../ui'
import { Readouts, SyncedVideo } from './SampleViewer'
import { SplitFrame } from './SplitFrame'

const ReplayCanvas = lazy(() => import('../ReplayCanvas').then((m) => ({ default: m.ReplayCanvas })))

type Mode = 'footage' | 'reconstruction' | 'compare'
const LABEL: Record<Mode, string> = { footage: 'Footage', reconstruction: 'Reconstruction', compare: 'Compare' }

/** The results page's replay: the sample viewer's frosted mode control and Compare split, on the page's own clock
 * (so the timeline and every "jump to this moment" drive it). Without footage (a bundled results-only sample) it is
 * the reconstruction alone. */
export function CaseReplay({ scene, footageUrl, inferred = [], brakeOnset = {} }: {
  scene: Scene; footageUrl: string | null; inferred?: string[]; brakeOnset?: Partial<Record<'A' | 'B', number>>
}) {
  const modes: Mode[] = footageUrl ? ['footage', 'reconstruction', 'compare'] : ['reconstruction']
  const [mode, setMode] = useState<Mode>(footageUrl ? 'compare' : 'reconstruction')
  const [split, setSplit] = useState(50)
  const [aspect, setAspect] = useState(16 / 9)
  const t = useReplay((s) => s.t)
  const setCamera = useReplay((s) => s.setCamera)
  useEffect(() => { setCamera(mode === 'reconstruction' ? 'top' : 'driverA') }, [mode, setCamera]) // Compare: from A's seat
  const gap = impactGap(scene.vehicles, scene.impact.t)
  const a = speedFromScene(scene, 'A', t)
  const b = speedFromScene(scene, 'B', t)
  const atImpact = nearImpact(t, scene.impact.t)

  const footage = footageUrl && <SyncedVideo src={footageUrl} offset={scene.clip_offset_s} onAspect={setAspect} />
  const replay = (
    <Suspense fallback={<div className="absolute inset-0 flex items-center justify-center"><Skeleton label="Loading the 3D replay" className="h-10 w-56" /></div>}>
      <ReplayCanvas scene={scene} inferred={inferred} brakeOnset={brakeOnset} compact />
    </Suspense>
  )
  return (
    <div className="space-y-3">
      {gap && (
        <p role="note" data-testid="impact-gap" className="rounded-lg bg-warn-soft px-4 py-2 text-xs text-warn-ink">
          At the impact the two footprints are still <span className="font-mono">{gap.distance.toFixed(1)} m</span> apart (dashed line):
          the measured positions disagree by about that much.
        </p>
      )}
      <div className="relative overflow-hidden rounded-2xl border border-slate-800 bg-graphite" style={{ aspectRatio: String(Math.max(aspect, 4 / 3)) }}>
        {mode === 'compare' && footage
          ? <SplitFrame split={split} onSplit={setSplit} left={footage} right={replay} />
          : mode === 'footage' ? footage : <div className="absolute inset-0">{replay}</div>}
        {mode === 'compare'
          ? <><Readouts a={a} b={b} impact={atImpact} side="left" /><Readouts a={a} b={b} impact={atImpact} side="right" /></>
          : <Readouts a={a} b={b} impact={atImpact} side={mode === 'footage' ? 'left' : 'right'} />}
        {modes.length > 1 && (
          <div className="pointer-events-none absolute inset-x-0 top-3 z-20 flex justify-center px-3">
            <Segmented label="View" className="pointer-events-auto" value={mode} onChange={setMode}
                       options={modes.map((m) => ({ id: m, label: LABEL[m] }))} />
          </div>
        )}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        {mode === 'reconstruction' ? <CameraTabs /> : <span className="text-xs text-slate-500">Compare and Footage look from A’s seat, like the dashcam.</span>}
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
          {scene.vehicles.some((v) => v.track.some((p) => p.kind)) && <TrailLegend onLight />}
          <a href="?page=how-it-works" className="text-xs text-slate-500 underline-offset-4 hover:underline">Reconstruction, not a recording · How it works</a>
        </div>
      </div>
    </div>
  )
}
