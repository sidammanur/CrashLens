import { lazy, Suspense, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { api, BASE } from '../../api'
import { rememberCase } from '../../lib/route'
import { focusRing, reducedMotion } from '../../lib/ui'
import { usePlaybackLoop } from '../../lib/usePlaybackLoop'
import {
  MEASUREMENT_DEMO, MODE_LABEL, modesFor, speedFromScene, nearImpact, readingAt, samplePath,
  type Readings, type SampleInfo, type TruthOverlay, type ViewerMode,
} from '../../lib/viewer'
import { createReplayStore, ReplayContext, SPEEDS, useReplay, useReplayApi, type CameraMode } from '../../store'
import type { Scene } from '../../types'
import { Segmented, Skeleton } from '../ui'
import { SplitFrame } from './SplitFrame'
import { asset, STATIC } from '../../lib/asset'

const ViewerReplay = lazy(() => import('./ViewerReplay'))

/** Each mode's camera: Compare looks from A's seat, like the dashcam; Truth from above, where the paths read best. */
const CAMERA: Record<ViewerMode, CameraMode> = { footage: 'driverA', reconstruction: 'chase', compare: 'driverA', truth: 'top' }
export const REAL_NOTE = 'Real-footage samples are available when you run CrashLens locally.'
/** A static (public) build has no API: no local samples, no full-case links, and no requests that would fail. */
const HAS_API = !STATIC

interface Loaded { slug: string; scene: Scene; readings: Readings | null; truth: TruthOverlay | null }

async function getJson<T>(url: string): Promise<T> {
  const r = await fetch(url)
  if (!r.ok) throw new Error(`${r.status}`)
  return (await r.json()) as T
}

function useMedia(q: string): boolean {
  const [narrow, setNarrow] = useState(() => typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia(q).matches)
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const m = window.matchMedia(q)
    const on = () => setNarrow(m.matches)
    m.addEventListener?.('change', on)
    return () => m.removeEventListener?.('change', on)
  }, [q])
  return narrow
}

/** The footage, kept in step with the replay clock (video time = t + the clip's offset). */
export function SyncedVideo({ src, poster, offset, onAspect }: { src: string; poster?: string; offset: number; onAspect: (a: number) => void }) {
  const ref = useRef<HTMLVideoElement | null>(null)
  const api = useReplayApi()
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
           onLoadedMetadata={(e) => {
             const v = e.currentTarget
             if (v.videoWidth && v.videoHeight) onAspect(v.videoWidth / v.videoHeight)
             // a seek made before the metadata arrived is dropped by the browser: seek again to the clock now
             v.currentTime = api.getState().t + offset
             v.playbackRate = api.getState().speed
             if (api.getState().playing) void v.play?.()?.catch(() => undefined)
           }}
           // a play() started before a pause can resolve after it: the clock is stopped, so stop the video on the playhead
           onPlay={(e) => { if (!api.getState().playing) { e.currentTarget.pause?.(); e.currentTarget.currentTime = api.getState().t + offset } }}
           onTimeUpdate={(e) => {
             const v = e.currentTarget, s = api.getState()
             if (!s.playing && Math.abs(v.currentTime - (s.t + offset)) > 0.04) { v.pause?.(); v.currentTime = s.t + offset }
           }}
           className="absolute inset-0 h-full w-full bg-black object-contain" />
  )
}

export function Chip({ children, tone = 'dark' }: { children: ReactNode; tone?: 'dark' | 'impact' }) {
  return (
    <span className={`t-value rounded px-2 py-1 ${
      tone === 'impact' ? 'bg-car-b text-white' : 'bg-panel text-ink'}`}>{children}</span>
  )
}

/** Speed chips and the impact marker, drawn the same way over either half. */
export function Readouts({ a, b, impact, side }: { a: number | null; b: number | null; impact: boolean; side: 'left' | 'right' }) {
  const fmt = (v: number | null) => (v === null ? '–' : `${Math.round(v)} mph`)
  const at = side === 'left' ? 'left-3' : 'right-3'
  return (
    <>
      {/* on the right, below the replay's signal box */}
      {impact && <div className={`pointer-events-none absolute ${side === 'left' ? 'top-16' : 'top-32'} ${at}`}><Chip tone="impact">Impact</Chip></div>}
      {/* a chip appears only once there is a measured value: no "A –" before playback or while a car is unseen */}
      <div className={`pointer-events-none absolute bottom-3 flex gap-2 ${at}`}>
        {a !== null && <Chip>A {fmt(a)}</Chip>}
        {b !== null && <Chip>B {fmt(b)}</Chip>}
      </div>
    </>
  )
}

function BoxOverlay({ box }: { box: [number, number, number, number] | null }) {
  if (!box) return null
  const [x0, y0, x1, y1] = box
  return (
    <div aria-hidden="true" className="pointer-events-none absolute rounded-sm border-2 border-car-b"
         style={{ left: `${x0 * 100}%`, top: `${y0 * 100}%`, width: `${(x1 - x0) * 100}%`, height: `${(y1 - y0) * 100}%` }}>
      <span className="absolute -top-5 left-0 rounded-sm bg-car-b px-1 font-mono text-[10px] text-white">B</span>
    </div>
  )
}

/** Portrait Footage mode: what was measured at this moment, under the footage. */
function ReadingsPane({ a, b, t, impactT, caption }: { a: number | null; b: number | null; t: number; impactT: number; caption?: string }) {
  const fmt = (v: number | null) => (v === null ? '–' : `${Math.round(v)}`)
  const dt = t - impactT
  return (
    <div role="group" aria-label="Readings at this moment" className="absolute inset-0 flex flex-col justify-center gap-6 bg-panel px-6 text-white">
      <div className="grid grid-cols-3 gap-4">
        {[['A', fmt(a), 'mph'], ['B', fmt(b), 'mph'], ['Impact', `${dt <= 0 ? '−' : '+'}${Math.abs(dt).toFixed(1)}`, 's']].map(([k, v, u]) => (
          <div key={k}>
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ink2">{k}</p>
            <p className="mt-1 text-4xl font-light tracking-[-0.03em]">{v}<span className="ml-1 text-sm text-ink2">{u}</span></p>
          </div>
        ))}
      </div>
      {caption && <p className="font-mono text-xs text-ink2">{caption}</p>}
      <p className="text-xs text-ink2">“–”: not measured at this moment. Speeds come only from frames where the vehicle was seen.</p>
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

function pickerChip(active: boolean, small = false): string {
  return `${small ? 'h-7 px-2.5 text-[13px]' : 'h-8 px-3 text-sm'} rounded border ${focusRing} disabled:cursor-not-allowed disabled:opacity-50 ${
    active ? 'border-ink text-ink' : 'border-line2 text-ink2 hover:border-line3'}`
}

/**
 * The sample viewer: footage, its 3D reconstruction, the two in one frame (Compare: a draggable split; stacked on
 * phones) and, for the rendered samples, the true path of B drawn over the reconstruction (Truth). One clock drives
 * every mode. Synthetic samples are static files (public/samples/); real samples are local-only cases from the API.
 */
interface ViewerProps {
  initial?: string
  initialMode?: ViewerMode
  /** portrait: taller than wide on desktop (the landing hero): Compare and Footage stack two 16:9 panes */
  layout?: 'landscape' | 'portrait'
  /** only these samples (the landing's rule panel shows one at a time); default: all */
  only?: string
  /** no picker, controls or caption: just the media (the landing's rule panel) */
  bare?: boolean
  /** ?sample=<slug> (and &mode=) picks the sample and mode; choosing another sample updates the address */
  deepLink?: boolean
}

const urlParam = (k: string): string | null =>
  typeof window === 'undefined' ? null : new URLSearchParams(window.location.search).get(k)

export function SampleViewer(props: ViewerProps) {
  const [store] = useState(createReplayStore) // its own clock: two viewers on a page never drive each other
  return <ReplayContext.Provider value={store}><Viewer {...props} /></ReplayContext.Provider>
}

function Viewer({ initial: initialProp, initialMode: modeProp = 'compare', layout = 'landscape', only, bare = false, deepLink = false }: ViewerProps) {
  const initial = (deepLink && urlParam('sample')) || initialProp
  const urlMode = deepLink ? urlParam('mode') : null
  const initialMode: ViewerMode = urlMode && urlMode in MODE_LABEL ? (urlMode as ViewerMode) : modeProp
  const replay = useReplayApi()
  const [synthetic, setSynthetic] = useState<SampleInfo[] | null>(null)
  const [local, setLocal] = useState<{ configured: boolean; samples: SampleInfo[] }>({ configured: false, samples: [] })
  const [localDone, setLocalDone] = useState(!HAS_API || bare) // the local (real) list has answered, or never will
  const [slug, setSlug] = useState<string | null>(null)
  const [mode, setMode] = useState<ViewerMode>(initialMode)
  const [data, setData] = useState<Loaded | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [split, setSplit] = useState(50)
  const [measure, setMeasure] = useState(true)
  const [aspect, setAspect] = useState(16 / 9)
  const [listed, setListed] = useState<Set<string>>(new Set()) // cases this app can open (bundled samples, your own)
  const narrow = useMedia('(max-width: 639px)')
  const wide = useMedia('(min-width: 1024px)')
  const portrait = layout === 'portrait' && wide
  usePlaybackLoop()
  const t = useReplay((s) => s.t)
  const duration = useReplay((s) => s.duration)
  const playing = useReplay((s) => s.playing)
  const speed = useReplay((s) => s.speed)

  useEffect(() => {
    let alive = true
    getJson<{ samples: SampleInfo[] }>(asset('/samples/index.json'))
      .then((d) => { if (!alive) return; setSynthetic(d.samples); setSlug((s) => s ?? only ?? initial ?? d.samples[0]?.slug ?? null) })
      .catch(() => alive && setSynthetic([]))
    if (HAS_API && !bare) {
      getJson<{ configured: boolean; samples: SampleInfo[] }>(`${BASE}/local-samples`)
        .then((d) => alive && setLocal({ configured: !!d.configured, samples: (d.samples ?? []).map((s) => ({ ...s, kind: 'real' as const })) }))
        .catch(() => undefined) // no local samples: the Real group shows its note
        .finally(() => alive && setLocalDone(true))
      api.listCases().then((cs) => alive && setListed(new Set(cs.map((c) => c.case_id)))).catch(() => undefined)
    }
    return () => { alive = false }
  }, [initial]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { if (only) setSlug(only) }, [only]) // the rule panel follows the active row

  useEffect(() => { // the rule panel loops (never under reduced motion)
    if (!bare || reducedMotion()) return
    return replay.subscribe((st, prev) => { if (prev.playing && !st.playing && st.t >= st.duration) st.play() })
  }, [bare, replay])

  const all = useMemo(() => [...local.samples, ...(synthetic ?? [])], [local, synthetic])
  useEffect(() => { // a deep link to a sample that isn't here: the first one instead
    if (synthetic && localDone && slug && !all.some((x) => x.slug === slug)) setSlug(only ?? synthetic[0]?.slug ?? null)
  }, [synthetic, localDone, slug, all, only])
  const choose = (next: string) => { // a picked sample; with deepLink the address follows, so it can be shared
    setSlug(next)
    if (!deepLink) return
    const q = new URLSearchParams(window.location.search)
    q.set('sample', next)
    window.history.replaceState({}, '', `${window.location.pathname}?${q.toString()}${window.location.hash}`)
  }
  const sample = all.find((s) => s.slug === slug) ?? null
  const modes = sample ? modesFor(sample.kind, sample.footage !== false) : modesFor('synthetic')
  const staticReal = (synthetic ?? []).filter((x) => x.kind === 'real') // public real-footage demos (derived data only)
  const syntheticOnly = (synthetic ?? []).filter((x) => x.kind !== 'real')
  const realChoices = [...local.samples, ...staticReal]
  const shown: ViewerMode = modes.includes(mode) ? mode : 'compare'

  useEffect(() => { // load the chosen sample's data
    if (!sample) return
    let alive = true
    setData(null)
    setLoadError(null)
    const load = sample.ready === undefined // from public/samples/ (static); local samples come from the API
      ? Promise.all([
        getJson<Scene>(samplePath(sample.slug, 'scene.json')),
        getJson<Readings>(samplePath(sample.slug, 'readings.json')).catch(() => null),
        getJson<TruthOverlay>(samplePath(sample.slug, 'truth.json')).catch(() => null),
      ])
      : Promise.all([getJson<Scene>(`${BASE}/cases/${sample.case_id}/scene`), Promise.resolve(null), Promise.resolve(null)])
    load.then(([scene, readings, truth]) => {
      if (!alive) return
      setData({ slug: sample.slug, scene, readings, truth })
      replay.getState().setDuration(scene.duration_s)
      if (!reducedMotion()) replay.getState().play() // reduced motion: nothing plays by itself
    }).catch(() => alive && setLoadError('This sample could not be loaded.'))
    return () => { alive = false }
  }, [sample?.slug, sample?.kind, sample?.case_id]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { replay.getState().setCamera(CAMERA[shown]) }, [shown, replay])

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

  const footage = sample && (
    <div className="absolute inset-0">
      <SyncedVideo key={footageSrc} src={footageSrc} poster={poster} offset={offset} onAspect={setAspect} />
      {measure && <BoxOverlay box={reading?.b ?? null} />}
    </div>
  )
  const replay3d = scene ? (
    <Suspense fallback={<ReplayFallback poster={poster} />}>
      <ViewerReplay scene={scene} mode={shown} truth={data?.truth ?? null} />
    </Suspense>
  ) : !loadError ? <ReplayFallback poster={poster} /> : null

  const stacked = (shown === 'compare' && (narrow || portrait)) || (shown === 'footage' && portrait)
  const frameStyle = { aspectRatio: String(aspect) }
  const singleStyle = { aspectRatio: String(portrait ? aspect / 2 : aspect) } // portrait: the height of two panes
  const truthErr = data?.truth?.error ?? sample?.error ?? null
  const before = truthErr ? (Math.round((impactT - truthErr.t) * 10) / 10).toFixed(1) : ''

  return (
    <section aria-label="Sample viewer" data-layout={layout} data-only={only ?? ''} className={bare ? '' : 'space-y-4'}>
      {/* sample picker: Real · Synthetic */}
      {!bare && <div className={`flex flex-wrap items-start ${portrait ? 'gap-x-6 gap-y-2' : 'gap-x-8 gap-y-3'}`}>
        <div role="radiogroup" aria-label="Real footage" className="flex flex-wrap items-center gap-2">
          <span className="mr-1 text-[14px] text-ink2">Real</span>
          {realChoices.length > 0
            ? realChoices.map((s) => (
              <button key={s.slug} type="button" role="radio" aria-checked={slug === s.slug} disabled={s.ready === false}
                      aria-label={s.ready !== false ? s.title : `${s.title} (${s.reason ?? 'not ready'})`} title={s.ready !== false ? undefined : s.reason ?? undefined}
                      onClick={() => choose(s.slug)} className={pickerChip(slug === s.slug, portrait)}>
                {s.title}
              </button>
            ))
            : <span className="text-sm text-ink2">{REAL_NOTE}</span>}
        </div>
        <div role="radiogroup" aria-label="Synthetic samples" className="flex flex-wrap items-center gap-2">
          <span className="mr-1 text-[14px] text-ink2">Synthetic</span>
          {synthetic === null
            ? <Skeleton label="Loading the samples" className="h-8 w-64" />
            : syntheticOnly.map((s) => (
              <button key={s.slug} type="button" role="radio" aria-checked={slug === s.slug} aria-label={s.title}
                      onClick={() => choose(s.slug)} className={pickerChip(slug === s.slug, portrait)}>
                {s.title}
              </button>
            ))}
        </div>
      </div>}

      {/* the media panel */}
      <div className="relative overflow-hidden rounded-2xl border border-line bg-panel">
        {stacked ? (
          <div className="grid gap-px bg-line2 pt-14">
            <div className="relative" style={frameStyle}>
              {footage}
              {measure && <Readouts a={aMph} b={bMph} impact={atImpact} side="left" />}
              <span className="absolute left-3 top-3"><Chip>Footage</Chip></span>
            </div>
            <div className="relative" style={frameStyle}>
              {shown === 'footage'
                ? <ReadingsPane a={aMph} b={bMph} t={t} impactT={impactT} caption={sample?.caption} />
                : <>
                  {replay3d}
                  {measure && <Readouts a={aMph} b={bMph} impact={atImpact} side="right" />}
                  <span className="absolute left-3 top-3"><Chip>Reconstruction</Chip></span>
                </>}
            </div>
          </div>
        ) : (
          <div className={portrait ? 'pt-14' : ''}><div className="relative" style={singleStyle}>
            {shown === 'compare'
              ? <SplitFrame split={split} onSplit={setSplit} left={footage} right={replay3d} />
              : shown === 'footage' ? footage : <div className="absolute inset-0">{replay3d}</div>}
            {measure && shown === 'compare' && (
              <>
                <Readouts a={aMph} b={bMph} impact={atImpact} side="left" />
                <Readouts a={aMph} b={bMph} impact={atImpact} side="right" />
              </>
            )}
            {measure && shown !== 'compare' && <Readouts a={aMph} b={bMph} impact={atImpact} side={shown === 'footage' ? 'left' : 'right'} />}
            {shown === 'truth' && measure && (
              <div className="pointer-events-none absolute bottom-3 left-3 flex flex-col items-start gap-2">
                <Chip>{truthErr ? `B position error ${truthErr.b_rel_m.toFixed(1)} m, ${before} s before impact` : 'B position error: not measured'}</Chip>
                <span className="rounded-full bg-panel/80 px-2.5 py-1 text-[11px] text-white backdrop-blur">- - - B&apos;s true path, from the render</span>
              </div>
            )}
          </div></div>
        )}
        {loadError && <p role="alert" className="absolute inset-x-0 top-1/2 text-center text-sm text-white">{loadError}</p>}
        {/* frosted segmented control (the same one as the replay's camera tabs) */}
        {!bare && <div className="pointer-events-none absolute inset-x-0 top-3 z-20 flex justify-center px-3">
          <Segmented label="View" className="pointer-events-auto" compact={narrow} value={shown} onChange={setMode}
                     options={modes.map((m) => ({ id: m, label: MODE_LABEL[m] }))} />
        </div>}
      </div>

      {/* one clock for every mode */}
      {!bare && <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <button type="button" onClick={() => replay.getState().toggle()} aria-label={playing ? 'Pause' : 'Play'}
                className={`flex h-10 w-10 items-center justify-center rounded-full bg-panel text-white ${focusRing}`}>
          <span aria-hidden="true">{playing ? '❚❚' : '▶'}</span>
        </button>
        <div role="radiogroup" aria-label="Playback speed" className="flex rounded-full border border-line p-0.5">
          {SPEEDS.map((s) => (
            <button key={s} type="button" role="radio" aria-checked={speed === s} onClick={() => replay.getState().setSpeed(s)}
                    className={`h-8 rounded-full px-2.5 font-mono text-xs ${focusRing} ${speed === s ? 'bg-line text-ink' : 'text-ink2'}`}>
              {s}×
            </button>
          ))}
        </div>
        <div className="relative min-w-[160px] flex-1">
          <input type="range" min={0} max={duration || 1} step={0.01} value={t} aria-label="Time" aria-valuetext={`${t.toFixed(2)} s`}
                 onChange={(e) => replay.getState().jumpTo(Number(e.target.value))} className="w-full" />
          {duration > 0 && (
            <span aria-hidden="true" className="pointer-events-none absolute -top-1 h-2 w-0.5 bg-car-b" style={{ left: `${(impactT / duration) * 100}%` }} />
          )}
        </div>
        <span className="w-14 font-mono text-xs text-ink2">{t.toFixed(1)} s</span>
        <button type="button" onClick={() => replay.getState().jumpTo(impactT)} disabled={!scene}
                className={`h-8 rounded-full border border-line px-3 text-sm text-ink disabled:opacity-50 ${focusRing}`}>Jump to impact</button>
        <button type="button" aria-pressed={measure} onClick={() => setMeasure((m) => !m)}
                className={`h-8 rounded-full border px-3 text-sm ${focusRing} ${measure ? 'border-accent bg-panel text-accent-text' : 'border-line text-ink2'}`}>
          Measurements
        </button>
      </div>}

      {/* one line per sample: what the verdict is, and where the full case is */}
      {sample && !bare && (
        <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1 text-sm">
          <span className="font-medium text-ink">{sample.title}</span>
          <span className="font-mono text-xs uppercase tracking-[0.1em] text-ink3">
            {sample.kind === 'synthetic' ? `Rendered, simulated clicks ±${sample.run?.click_noise_px ?? 1.5} px`
              : sample.footage === false ? 'Real footage, reconstruction only' : 'Real footage, local only'}
          </span>
          <span className={sample.demo ? 'text-ink2' : 'font-mono text-ink2'}>{sample.demo === 'measurement' ? MEASUREMENT_DEMO : sample.caption ?? ''}</span>
          {sample.abstain_note && <span className="text-ink2">{sample.abstain_note}</span>}
          {sample.credit && (
            <span className="text-ink3">
              Video by <a href={sample.credit.creator_url} target="_blank" rel="noopener noreferrer" className={`underline underline-offset-4 ${focusRing}`}>{sample.credit.creator}</a>
              {' '}on Pexels ·{' '}
              <a href={sample.credit.url} target="_blank" rel="noopener noreferrer" className={`text-accent-text underline-offset-4 hover:underline ${focusRing}`}>Watch the original on Pexels ↗</a>
            </span>
          )}
          <a href="?page=how-it-works" className={`text-ink3 underline-offset-4 hover:underline ${focusRing}`}>Reconstruction, not a recording</a>
          {caseOpen && sample.case_id && (
            <a href={`?case=${sample.case_id}`} onClick={() => rememberCase(sample.case_id!)} className={`text-accent-text underline-offset-4 hover:underline ${focusRing}`}>
              Open the full case →
            </a>
          )}
        </p>
      )}
    </section>
  )
}
