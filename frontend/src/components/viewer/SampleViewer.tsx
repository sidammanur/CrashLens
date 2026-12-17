import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from 'react'
import { api, BASE } from '../../api'
import { rememberCase } from '../../lib/route'
import { focusRing, reducedMotion } from '../../lib/ui'
import { usePlaybackLoop } from '../../lib/usePlaybackLoop'
import {
  clampSplit, MODE_LABEL, modesFor, nearImpact, readingAt, samplePath,
  type Readings, type SampleInfo, type TruthOverlay, type ViewerMode,
} from '../../lib/viewer'
import { SPEEDS, useReplay, type CameraMode } from '../../store'
import type { Scene } from '../../types'
import { Segmented, Skeleton } from '../ui'

const ViewerReplay = lazy(() => import('./ViewerReplay'))

const MPH = 2.236936
/** Each mode's camera: Compare looks from A's seat, like the dashcam; Truth from above, where the paths read best. */
const CAMERA: Record<ViewerMode, CameraMode> = { footage: 'driverA', reconstruction: 'chase', compare: 'driverA', truth: 'top' }
export const REAL_NOTE = 'Real-footage samples are available when you run CrashLens locally.'
/** A static (public) build has no API: no local samples, no full-case links, and no requests that would fail. */
const HAS_API = import.meta.env.VITE_STATIC !== '1'

interface Loaded { slug: string; scene: Scene; readings: Readings | null; truth: TruthOverlay | null }

async function getJson<T>(url: string): Promise<T> {
  const r = await fetch(url)
  if (!r.ok) throw new Error(`${r.status}`)
  return (await r.json()) as T
}

/** Speeds from the reconstruction where there are no per-frame readings (real samples): measured samples only. */
function speedFromScene(scene: Scene, id: 'A' | 'B', t: number): number | null {
  const tr = scene.vehicles.find((v) => v.id === id)?.track ?? []
  if (tr.length === 0) return null
  let best = tr[0]
  for (const p of tr) if (Math.abs(p.t - t) < Math.abs(best.t - t)) best = p
  if (Math.abs(best.t - t) > 0.06 || (best.kind && best.kind !== 'measured' && best.kind !== 'interpolated')) return null
  return Math.round(best.speed * MPH * 10) / 10
}

function useNarrow(): boolean {
  const q = '(max-width: 639px)'
  const [narrow, setNarrow] = useState(() => typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia(q).matches)
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const m = window.matchMedia(q)
    const on = () => setNarrow(m.matches)
    m.addEventListener?.('change', on)
    return () => m.removeEventListener?.('change', on)
  }, [])
  return narrow
}

/** The footage, kept in step with the replay clock (video time = t + the clip's offset). */
function SyncedVideo({ src, poster, offset, onAspect }: { src: string; poster?: string; offset: number; onAspect: (a: number) => void }) {
  const ref = useRef<HTMLVideoElement | null>(null)
  const t = useReplay((s) => s.t)
  const playing = useReplay((s) => s.playing)
  const speed = useReplay((s) => s.speed)
  useEffect(() => {
    const v = ref.current
    if (!v) return
    v.playbackRate = speed
    if (playing) void v.play?.()?.catch(() => undefined)
    else v.pause?.()
  }, [playing, speed])
  useEffect(() => {
    const v = ref.current
    if (!v) return
    if (Math.abs(v.currentTime - (t + offset)) > (playing ? 0.2 : 0.04)) v.currentTime = t + offset
  }, [t, offset, playing])
  return (
    <video ref={ref} src={src} poster={poster} muted playsInline preload="metadata" aria-label="Footage, in step with the reconstruction"
           onLoadedMetadata={(e) => { const v = e.currentTarget; if (v.videoWidth && v.videoHeight) onAspect(v.videoWidth / v.videoHeight) }}
           className="absolute inset-0 h-full w-full bg-black object-contain" />
  )
}

function Chip({ children, tone = 'dark' }: { children: ReactNode; tone?: 'dark' | 'impact' }) {
  return (
    <span className={`rounded-full px-2.5 py-1 font-mono text-[11px] uppercase tracking-[0.08em] backdrop-blur ${
      tone === 'impact' ? 'bg-driverB text-white' : 'bg-graphite/80 text-white'}`}>{children}</span>
  )
}

/** Speed chips and the impact marker, drawn the same way over either half. */
function Readouts({ a, b, impact, side }: { a: number | null; b: number | null; impact: boolean; side: 'left' | 'right' }) {
  const fmt = (v: number | null) => (v === null ? '–' : `${Math.round(v)} mph`)
  const at = side === 'left' ? 'left-3' : 'right-3'
  return (
    <>
      {/* on the right, below the replay's signal box */}
      {impact && <div className={`pointer-events-none absolute ${side === 'left' ? 'top-16' : 'top-32'} ${at}`}><Chip tone="impact">Impact</Chip></div>}
      <div className={`pointer-events-none absolute bottom-3 flex gap-2 ${at}`}>
        <Chip>A {fmt(a)}</Chip>
        <Chip>B {fmt(b)}</Chip>
      </div>
    </>
  )
}

function BoxOverlay({ box }: { box: [number, number, number, number] | null }) {
  if (!box) return null
  const [x0, y0, x1, y1] = box
  return (
    <div aria-hidden="true" className="pointer-events-none absolute rounded-sm border-2 border-driverB"
         style={{ left: `${x0 * 100}%`, top: `${y0 * 100}%`, width: `${(x1 - x0) * 100}%`, height: `${(y1 - y0) * 100}%` }}>
      <span className="absolute -top-5 left-0 rounded-sm bg-driverB px-1 font-mono text-[10px] text-white">B</span>
    </div>
  )
}

/** The poster and a skeleton while the 3D part loads. */
function ReplayFallback({ poster }: { poster?: string }) {
  return (
    <div className="absolute inset-0">
      {poster && <img src={poster} alt="" className="h-full w-full object-cover opacity-60" />}
      <div className="absolute inset-0 flex items-center justify-center"><Skeleton label="Loading the 3D reconstruction" className="h-10 w-56" /></div>
    </div>
  )
}

function pickerChip(active: boolean): string {
  return `h-8 rounded-full border px-3 text-sm ${focusRing} disabled:cursor-not-allowed disabled:opacity-50 ${
    active ? 'border-graphite bg-graphite text-white' : 'border-slate-800 text-slate-300 hover:border-slate-600'}`
}

/**
 * The sample viewer: footage, its 3D reconstruction, the two in one frame (Compare: a draggable split; stacked on
 * phones) and, for the rendered samples, the true path of B drawn over the reconstruction (Truth). One clock drives
 * every mode. Synthetic samples are static files (public/samples/); real samples are local-only cases from the API.
 */
export function SampleViewer({ initial, initialMode = 'compare' }: { initial?: string; initialMode?: ViewerMode }) {
  const [synthetic, setSynthetic] = useState<SampleInfo[] | null>(null)
  const [local, setLocal] = useState<{ configured: boolean; samples: SampleInfo[] }>({ configured: false, samples: [] })
  const [slug, setSlug] = useState<string | null>(null)
  const [mode, setMode] = useState<ViewerMode>(initialMode)
  const [data, setData] = useState<Loaded | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [split, setSplit] = useState(50)
  const [measure, setMeasure] = useState(true)
  const [aspect, setAspect] = useState(16 / 9)
  const [listed, setListed] = useState<Set<string>>(new Set()) // cases this app can open (bundled samples, your own)
  const frame = useRef<HTMLDivElement | null>(null)
  const narrow = useNarrow()
  usePlaybackLoop()
  const t = useReplay((s) => s.t)
  const duration = useReplay((s) => s.duration)
  const playing = useReplay((s) => s.playing)
  const speed = useReplay((s) => s.speed)

  useEffect(() => {
    let alive = true
    getJson<{ samples: SampleInfo[] }>('/samples/index.json')
      .then((d) => { if (!alive) return; setSynthetic(d.samples); setSlug((s) => s ?? initial ?? d.samples[0]?.slug ?? null) })
      .catch(() => alive && setSynthetic([]))
    if (HAS_API) {
      getJson<{ configured: boolean; samples: SampleInfo[] }>(`${BASE}/local-samples`)
        .then((d) => alive && setLocal({ configured: !!d.configured, samples: (d.samples ?? []).map((s) => ({ ...s, kind: 'real' as const })) }))
        .catch(() => undefined) // no local samples: the Real group shows its note
      api.listCases().then((cs) => alive && setListed(new Set(cs.map((c) => c.case_id)))).catch(() => undefined)
    }
    return () => { alive = false }
  }, [initial])

  const all = useMemo(() => [...local.samples, ...(synthetic ?? [])], [local, synthetic])
  const sample = all.find((s) => s.slug === slug) ?? null
  const modes = sample ? modesFor(sample.kind) : modesFor('synthetic')
  const shown: ViewerMode = modes.includes(mode) ? mode : 'compare'

  useEffect(() => { // load the chosen sample's data
    if (!sample) return
    let alive = true
    setData(null)
    setLoadError(null)
    const load = sample.kind === 'synthetic'
      ? Promise.all([
        getJson<Scene>(samplePath(sample.slug, 'scene.json')),
        getJson<Readings>(samplePath(sample.slug, 'readings.json')).catch(() => null),
        getJson<TruthOverlay>(samplePath(sample.slug, 'truth.json')).catch(() => null),
      ])
      : Promise.all([getJson<Scene>(`${BASE}/cases/${sample.case_id}/scene`), Promise.resolve(null), Promise.resolve(null)])
    load.then(([scene, readings, truth]) => {
      if (!alive) return
      setData({ slug: sample.slug, scene, readings, truth })
      useReplay.getState().setDuration(scene.duration_s)
      if (!reducedMotion()) useReplay.getState().play() // reduced motion: nothing plays by itself
    }).catch(() => alive && setLoadError('This sample could not be loaded.'))
    return () => { alive = false }
  }, [sample?.slug, sample?.kind, sample?.case_id]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { useReplay.getState().setCamera(CAMERA[shown]) }, [shown])

  const caseOpen = !!sample?.case_id && listed.has(sample.case_id) // the full case opens only where it's installed
  const scene = data && sample && data.slug === sample.slug ? data.scene : null
  const impactT = scene?.impact.t ?? sample?.impact_t ?? 0
  const offset = scene?.clip_offset_s ?? 0
  const reading = readingAt(data?.readings ?? null, t)
  const aMph = data?.readings ? reading?.aMph ?? null : scene ? speedFromScene(scene, 'A', t) : null
  const bMph = data?.readings ? reading?.bMph ?? null : scene ? speedFromScene(scene, 'B', t) : null
  const atImpact = !!scene && nearImpact(t, impactT)
  const footageSrc = sample?.kind === 'real' ? `${BASE}/cases/${sample.case_id}/video` : sample ? samplePath(sample.slug, 'footage.mp4') : ''
  const poster = sample?.kind === 'synthetic' ? samplePath(sample.slug, 'poster.jpg') : undefined

  const dragTo = useCallback((clientX: number) => {
    const r = frame.current?.getBoundingClientRect()
    if (r && r.width > 0) setSplit(clampSplit(((clientX - r.left) / r.width) * 100))
  }, [])
  const onDividerKey = (e: KeyboardEvent) => {
    const step = e.shiftKey ? 10 : 2
    const next = { ArrowLeft: -step, ArrowRight: step } as Record<string, number>
    if (e.key in next) { e.preventDefault(); setSplit((s) => clampSplit(s + next[e.key])) }
    if (e.key === 'Home') { e.preventDefault(); setSplit(5) }
    if (e.key === 'End') { e.preventDefault(); setSplit(95) }
  }
  const onDividerDown = (e: PointerEvent<HTMLDivElement>) => {
    e.currentTarget.setPointerCapture?.(e.pointerId)
    dragTo(e.clientX)
  }

  const footage = sample && (
    <div className="absolute inset-0">
      <SyncedVideo key={footageSrc} src={footageSrc} poster={poster} offset={offset} onAspect={setAspect} />
      {measure && <BoxOverlay box={reading?.b ?? null} />}
    </div>
  )
  const replay = scene ? (
    <Suspense fallback={<ReplayFallback poster={poster} />}>
      <ViewerReplay scene={scene} mode={shown} truth={data?.truth ?? null} />
    </Suspense>
  ) : !loadError ? <ReplayFallback poster={poster} /> : null

  const stacked = shown === 'compare' && narrow
  const frameStyle = { aspectRatio: String(aspect) }
  const truthErr = data?.truth?.error ?? sample?.error ?? null
  const before = truthErr ? (Math.round((impactT - truthErr.t) * 10) / 10).toFixed(1) : ''

  return (
    <section aria-label="Sample viewer" className="space-y-4">
      {/* sample picker: Real · Synthetic */}
      <div className="flex flex-wrap items-start gap-x-8 gap-y-3">
        <div role="radiogroup" aria-label="Real footage" className="flex flex-wrap items-center gap-2">
          <span className="mr-1 font-mono text-[11px] uppercase tracking-[0.14em] text-slate-500">Real</span>
          {local.configured
            ? local.samples.map((s) => (
              <button key={s.slug} type="button" role="radio" aria-checked={slug === s.slug} disabled={!s.ready}
                      aria-label={s.ready ? s.title : `${s.title} (${s.reason ?? 'not ready'})`} title={s.ready ? undefined : s.reason ?? undefined}
                      onClick={() => setSlug(s.slug)} className={pickerChip(slug === s.slug)}>
                {s.title}
              </button>
            ))
            : <span className="text-sm text-slate-400">{REAL_NOTE}</span>}
        </div>
        <div role="radiogroup" aria-label="Synthetic samples" className="flex flex-wrap items-center gap-2">
          <span className="mr-1 font-mono text-[11px] uppercase tracking-[0.14em] text-slate-500">Synthetic</span>
          {synthetic === null
            ? <Skeleton label="Loading the samples" className="h-8 w-64" />
            : synthetic.map((s) => (
              <button key={s.slug} type="button" role="radio" aria-checked={slug === s.slug} aria-label={s.title}
                      onClick={() => setSlug(s.slug)} className={pickerChip(slug === s.slug)}>
                {s.title}
              </button>
            ))}
        </div>
      </div>

      {/* the media panel */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-800 bg-graphite">
        {stacked ? (
          <div className="grid gap-px bg-graphite-700 pt-14">
            <div className="relative" style={frameStyle}>
              {footage}
              {measure && <Readouts a={aMph} b={bMph} impact={atImpact} side="left" />}
              <span className="absolute left-3 top-3"><Chip>Footage</Chip></span>
            </div>
            <div className="relative" style={frameStyle}>
              {replay}
              {measure && <Readouts a={aMph} b={bMph} impact={atImpact} side="right" />}
              <span className="absolute left-3 top-3"><Chip>Reconstruction</Chip></span>
            </div>
          </div>
        ) : (
          <div ref={frame} className="relative" style={frameStyle}>
            {(shown === 'footage' || shown === 'compare') && footage}
            {shown !== 'footage' && (
              <div className="absolute inset-0" style={shown === 'compare' ? { clipPath: `inset(0 0 0 ${split}%)` } : undefined}>
                {replay}
              </div>
            )}
            {measure && shown === 'compare' && (
              <>
                <Readouts a={aMph} b={bMph} impact={atImpact} side="left" />
                <Readouts a={aMph} b={bMph} impact={atImpact} side="right" />
              </>
            )}
            {measure && shown !== 'compare' && <Readouts a={aMph} b={bMph} impact={atImpact} side={shown === 'footage' ? 'left' : 'right'} />}
            {shown === 'compare' && (
              <div role="slider" tabIndex={0} aria-label="Split between the footage and the reconstruction" aria-orientation="horizontal"
                   aria-valuemin={5} aria-valuemax={95} aria-valuenow={Math.round(split)} aria-valuetext={`${Math.round(split)}% footage`}
                   onKeyDown={onDividerKey} onPointerDown={onDividerDown}
                   onPointerMove={(e) => { if (e.buttons === 1) dragTo(e.clientX) }}
                   className={`absolute inset-y-0 z-10 -ml-4 flex w-8 cursor-ew-resize touch-none items-center justify-center ${focusRing}`}
                   style={{ left: `${split}%` }}>
                <span className="h-full w-0.5 bg-white/90 shadow" aria-hidden="true" />
                <span className="absolute flex h-9 w-9 items-center justify-center rounded-full border border-white/70 bg-white/80 text-graphite shadow backdrop-blur" aria-hidden="true">⇆</span>
              </div>
            )}
            {shown === 'truth' && measure && (
              <div className="pointer-events-none absolute bottom-3 left-3 flex flex-col items-start gap-2">
                <Chip>{truthErr ? `B position error ${truthErr.b_rel_m.toFixed(1)} m, ${before} s before impact` : 'B position error: not measured'}</Chip>
                <span className="rounded-full bg-graphite/80 px-2.5 py-1 text-[11px] text-white backdrop-blur">- - - B&apos;s true path, from the render</span>
              </div>
            )}
          </div>
        )}
        {loadError && <p role="alert" className="absolute inset-x-0 top-1/2 text-center text-sm text-white">{loadError}</p>}
        {/* frosted segmented control (the same one as the replay's camera tabs) */}
        <div className="pointer-events-none absolute inset-x-0 top-3 z-20 flex justify-center px-3">
          <Segmented label="View" className="pointer-events-auto" compact={narrow} value={shown} onChange={setMode}
                     options={modes.map((m) => ({ id: m, label: MODE_LABEL[m] }))} />
        </div>
      </div>

      {/* one clock for every mode */}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <button type="button" onClick={() => useReplay.getState().toggle()} aria-label={playing ? 'Pause' : 'Play'}
                className={`flex h-10 w-10 items-center justify-center rounded-full bg-graphite text-white ${focusRing}`}>
          <span aria-hidden="true">{playing ? '❚❚' : '▶'}</span>
        </button>
        <div role="radiogroup" aria-label="Playback speed" className="flex rounded-full border border-slate-800 p-0.5">
          {SPEEDS.map((s) => (
            <button key={s} type="button" role="radio" aria-checked={speed === s} onClick={() => useReplay.getState().setSpeed(s)}
                    className={`h-8 rounded-full px-2.5 font-mono text-xs ${focusRing} ${speed === s ? 'bg-slate-800 text-slate-100' : 'text-slate-400'}`}>
              {s}×
            </button>
          ))}
        </div>
        <div className="relative min-w-[160px] flex-1">
          <input type="range" min={0} max={duration || 1} step={0.01} value={t} aria-label="Time" aria-valuetext={`${t.toFixed(2)} s`}
                 onChange={(e) => useReplay.getState().jumpTo(Number(e.target.value))} className="w-full" />
          {duration > 0 && (
            <span aria-hidden="true" className="pointer-events-none absolute -top-1 h-2 w-0.5 bg-driverB" style={{ left: `${(impactT / duration) * 100}%` }} />
          )}
        </div>
        <span className="w-14 font-mono text-xs text-slate-400">{t.toFixed(1)} s</span>
        <button type="button" onClick={() => useReplay.getState().jumpTo(impactT)} disabled={!scene}
                className={`h-8 rounded-full border border-slate-800 px-3 text-sm text-slate-100 disabled:opacity-50 ${focusRing}`}>Jump to impact</button>
        <button type="button" aria-pressed={measure} onClick={() => setMeasure((m) => !m)}
                className={`h-8 rounded-full border px-3 text-sm ${focusRing} ${measure ? 'border-accent bg-accent-soft text-accent' : 'border-slate-800 text-slate-400'}`}>
          Measurements
        </button>
      </div>

      {/* one line per sample: what the verdict is, and where the full case is */}
      {sample && (
        <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1 text-sm">
          <span className="font-medium text-slate-100">{sample.title}</span>
          <span className="font-mono text-xs uppercase tracking-[0.1em] text-slate-500">
            {sample.kind === 'real' ? 'Real footage · local only' : `Rendered · simulated clicks ±${sample.run?.click_noise_px ?? 1.5} px`}
          </span>
          <span className="font-mono text-slate-300">{sample.caption ?? ''}</span>
          <a href="?page=how-it-works" className={`text-slate-500 underline-offset-4 hover:underline ${focusRing}`}>Reconstruction, not a recording</a>
          {caseOpen && sample.case_id && (
            <a href={`?case=${sample.case_id}`} onClick={() => rememberCase(sample.case_id!)} className={`text-accent underline-offset-4 hover:underline ${focusRing}`}>
              Open the full case →
            </a>
          )}
        </p>
      )}
    </section>
  )
}
