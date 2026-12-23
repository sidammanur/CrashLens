import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { impactGap } from '../../lib/impactGap'
import { nearImpact, speedFromScene, type TruthOverlay } from '../../lib/viewer'
import { SPEEDS, useReplay } from '../../store'
import { usePlaybackLoop } from '../../lib/usePlaybackLoop'
import { dashKinds } from '../../lib/laneDashes'
import { LaneScrubber } from '../road/LaneScrubber'
import { TruthGhost } from './ViewerReplay'
import type { Scene } from '../../types'
import { CameraTabs } from '../CameraTabs'
import { TrailLegend } from '../Trails'
import { Skeleton } from '../ui'
import { SyncedVideo } from './SampleViewer'
import { ViewerStrip } from './ViewerStrip'
import { inferredRedNote } from '../../lib/sampleOutcome'
import { SplitFrame } from './SplitFrame'

const ReplayCanvas = lazy(() => import('../ReplayCanvas').then((m) => ({ default: m.ReplayCanvas })))

type Mode = 'side' | 'footage' | 'reconstruction' | 'compare'
const LABEL: Record<Mode, string> = { side: 'Side by side', footage: 'Footage', reconstruction: 'Reconstruction', compare: 'Compare' }

/** The results page's replay: the sample viewer's frosted mode control and Compare split, on the page's own clock
 * (so the timeline and every "jump to this moment" drive it). Without footage (a bundled results-only sample) it is
 * the reconstruction alone. */
/** `truth` (rendered samples only): Options can draw where car B really was over the reconstruction. */
export function CaseReplay({ scene, footageUrl, inferred = [], brakeOnset = {}, truth = null, lightsNote = null }: {
  scene: Scene; footageUrl: string | null; inferred?: string[]; brakeOnset?: Partial<Record<'A' | 'B', number>>; truth?: TruthOverlay | null
  lightsNote?: string | null // rendered samples: which way the red lights in the footage face
}) {
  const modes: Mode[] = footageUrl ? ['side', 'footage', 'reconstruction', 'compare'] : ['reconstruction']
  // the result opens on the footage beside the 3D from above (docs/redesign/kit/mockup/local-result.html)
  const [mode, setModeState] = useState<Mode>(footageUrl ? 'side' : 'reconstruction')
  const picked = useRef(false) // the person chose a view: never change it under them
  const setMode = (m: Mode) => { picked.current = true; setModeState(m) }
  // the footage often arrives after the scene (an uploaded clip's recon loads second): open side by side then
  useEffect(() => { if (footageUrl && !picked.current) setModeState('side') }, [footageUrl])
  const [showTruth, setShowTruth] = useState(false)
  const [split, setSplit] = useState(50)
  const [aspect, setAspect] = useState(16 / 9)
  const t = useReplay((s) => s.t)
  const playing = useReplay((s) => s.playing)
  const speed = useReplay((s) => s.speed)
  const toggle = useReplay((s) => s.toggle)
  const setSpeed = useReplay((s) => s.setSpeed)
  const jumpTo = useReplay((s) => s.jumpTo)
  usePlaybackLoop()
  const dashes = useMemo(() => {
    const n = 48 // dashes across the clip
    return dashKinds(scene.vehicles.map((v) => v.track), Array.from({ length: n }, (_, k) => ((k + 0.5) / n) * scene.duration_s))
  }, [scene])
  const setCamera = useReplay((s) => s.setCamera)
  useEffect(() => { setCamera(mode === 'reconstruction' || mode === 'side' ? 'top' : 'driverA') }, [mode, setCamera]) // Compare: from A's seat
  const gap = impactGap(scene.vehicles, scene.impact.t)
  const a = speedFromScene(scene, 'A', t)
  const b = speedFromScene(scene, 'B', t)
  const atImpact = nearImpact(t, scene.impact.t)

  const footage = footageUrl && <SyncedVideo src={footageUrl} offset={scene.clip_offset_s} onAspect={setAspect} />
  const replay = (
    <Suspense fallback={<div className="absolute inset-0 flex items-center justify-center"><Skeleton label="Loading the 3D replay" className="h-10 w-56" /></div>}>
      <ReplayCanvas scene={scene} inferred={inferred} brakeOnset={brakeOnset} compact hud={false}
                    extras={showTruth && truth ? <TruthGhost truth={truth} /> : null} />
    </Suspense>
  )
  return (
    <div className="space-y-3">
      {gap && (
        <p role="note" data-testid="impact-gap" className="rounded-lg bg-panel px-4 py-2 text-xs text-accent-text">
          At the impact the two footprints are still <span className="font-mono">{gap.distance.toFixed(1)} m</span> apart (dashed line):
          the measured positions disagree by about that much.
        </p>
      )}
      {mode === 'side' && footage ? (
        <div className="grid gap-3 md:grid-cols-2">
          <div className="relative overflow-hidden border border-line2 bg-panel" style={{ aspectRatio: String(Math.max(aspect, 4 / 3)) }} aria-label="Footage" role="group">{footage}</div>
          <div className="relative overflow-hidden border border-line2 bg-panel" style={{ aspectRatio: String(Math.max(aspect, 4 / 3)) }} aria-label="Reconstruction, from above" role="group">
            <div className="absolute inset-0">{replay}</div>
          </div>
        </div>
      ) : (
      <div className="relative overflow-hidden bg-panel" style={{ aspectRatio: String(Math.max(aspect, 4 / 3)) }}>
        {mode === 'compare' && footage
          ? <SplitFrame split={split} onSplit={setSplit} left={footage} right={replay} />
          : mode === 'footage' ? footage : <div className="absolute inset-0">{replay}</div>}
      </div>
      )}
      <ViewerStrip scene={scene} inferred={inferred} a={a} b={b} impact={atImpact} />
      <div className="flex items-center gap-4 font-sans">
        <button type="button" onClick={() => toggle()} aria-label={playing ? 'Pause' : 'Play'}
                className="focus-ring flex h-10 w-10 shrink-0 items-center justify-center rounded bg-panel text-ink">
          <span aria-hidden="true" className="t-body">{playing ? '❚❚' : '▶'}</span>
        </button>
        <div className="min-w-0 flex-1 rounded bg-panel px-3">
          <LaneScrubber t={t} duration={scene.duration_s} impactT={scene.impact.t} dashes={dashes} onSeek={jumpTo} />
        </div>
        <details data-options className="relative shrink-0">
          <summary className="focus-ring t-label cursor-pointer list-none rounded border border-line2 px-3 py-2 text-ink">Options</summary>
          <div className="absolute right-0 z-30 mt-2 w-72 space-y-4 rounded border border-line2 bg-panel p-4 text-ink">
            {modes.length > 1 && (
              <div role="radiogroup" aria-label="View" className="grid grid-cols-2 gap-1 font-sans">
                {modes.map((m) => (
                  <button key={m} type="button" role="radio" aria-checked={mode === m} onClick={() => setMode(m)}
                          className={`focus-ring min-h-[44px] rounded px-2 text-[14px] ${mode === m ? 'border border-line3 text-ink' : 'text-ink2 hover:text-ink'}`}>
                    {LABEL[m]}
                  </button>
                ))}
              </div>
            )}
            <div role="radiogroup" aria-label="Playback speed" className="flex gap-2">
              {SPEEDS.map((sp) => (
                <button key={sp} type="button" role="radio" aria-checked={speed === sp} onClick={() => setSpeed(sp)}
                        className={`focus-ring t-value rounded border px-2 py-1 ${speed === sp ? 'border-ink' : 'border-line2 text-ink2'}`}>{sp}×</button>
              ))}
            </div>
            {mode === 'reconstruction' && <CameraTabs />}
            {truth && (
              <label className="t-small flex items-start gap-2">
                <input type="checkbox" checked={showTruth} className="mt-1 accent-ink"
                       onChange={(e) => { setShowTruth(e.target.checked); if (e.target.checked) { setMode('reconstruction'); setCamera('top') } }} />
                <span>
                  Truth: show where car B really was (dashed){truth.error ? `; off by ${truth.error.b_rel_m.toFixed(1)} m ${(scene.impact.t - truth.error.t).toFixed(1)} s before impact` : ''}
                </span>
              </label>
            )}
            {scene.vehicles.some((v) => v.track.some((p) => p.kind)) && <TrailLegend />}
            <a href="?page=how-it-works" className="t-small block text-ink2 underline underline-offset-4">How the reconstruction is made</a>
          </div>
        </details>
      </div>
      {lightsNote && <p className="text-[15px] text-ink2" data-testid="lights-note">{lightsNote}</p>}
      {!lightsNote && inferredRedNote(scene, inferred) && <p className="t-small text-ink2" data-testid="inferred-note">{inferredRedNote(scene, inferred)}</p>}
    </div>
  )
}
