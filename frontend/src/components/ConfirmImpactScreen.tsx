import { useEffect, useRef, useState } from 'react'
import { api, BASE } from '../api'
import type { Layout, RoadView, Status, VideoInfo } from '../types'
import { clampView } from '../lib/roadView'
import { RoadViewPicker } from './RoadViewPicker'

const LONG_S = 45

/** 4.3 s for short clips; 2:14.3 once minutes matter. */
function fmtTime(t: number, long: boolean): string {
  if (!long) return `${t.toFixed(1)} s`
  const m = Math.floor(t / 60)
  const s = t - m * 60
  return `${m}:${s.toFixed(1).padStart(4, '0')}`
}

export function ConfirmImpactScreen({ caseId, onConfirmed }: { caseId: string; onConfirmed: (s: Status) => void }) {
  const [info, setInfo] = useState<VideoInfo | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [now, setNow] = useState(0) // seconds into the ORIGINAL video
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [source, setSource] = useState<'crop' | 'full'>('full')
  const [wholeStrip, setWholeStrip] = useState(false)
  const pendingSeek = useRef<number | null>(null)
  const video = useRef<HTMLVideoElement>(null)
  const [layout, setLayout] = useState<Layout | null>(null)
  const [roadView, setRoadView] = useState<RoadView | null>(null)

  useEffect(() => {
    let alive = true
    api.getVideoInfo(caseId)
      .then((v) => {
        if (!alive) return
        setInfo(v)
        if (v.impact.crop) {
          setSource('crop')
          setNow(v.impact.auto_t ?? v.impact.crop.start_s)
          pendingSeek.current = v.impact.auto_t
        }
      })
      .catch((e: unknown) => alive && setLoadError(e instanceof Error ? e.message : String(e)))
    api.getLayout(caseId)
      .then((l) => { if (alive) setLayout(l) })
      .catch(() => { /* no layout check available: treat the frame as one camera view */ })
    return () => { alive = false }
  }, [caseId])

  if (loadError) return <p role="alert" className="text-red-300">Could not load the analysis: {loadError}</p>
  if (!info) return <p role="status" className="text-slate-400">Loading analysis…</p>

  const long = info.duration_s > LONG_S
  const fmt = (t: number) => fmtTime(t, long)
  const crop = info.impact.crop ?? null
  const offset = source === 'crop' && crop ? crop.start_s : 0
  const inCrop = (t: number) => crop !== null && t >= crop.start_s && t <= crop.end_s

  const seek = (t: number) => {
    setNow(t)
    if (source === 'crop' && !inCrop(t)) {
      pendingSeek.current = t // switch to the full video, seek once it has loaded
      setSource('full')
      return
    }
    if (video.current) video.current.currentTime = t - offset
  }
  const needsView = layout !== null && layout.kind !== 'single_view'
  const view = needsView
    ? roadView ?? clampView(layout?.suggested_crop ?? { x: 0, y: 0, w: info.width, h: info.height }, info.width, info.height)
    : null
  const confirm = async (t: number) => {
    setBusy(true)
    setError(null)
    try {
      onConfirmed(await api.postImpact(caseId, t, view))
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
      setBusy(false)
    }
  }

  const auto = info.impact.auto_t
  const cands = info.impact.candidates ?? []
  const step = 1 / info.thumb_fps
  // Long footage: the strip shows the neighbourhood of the current moment unless the user asks for all of it.
  const strip = info.thumbs
    .map((_, n) => n)
    .filter((n) => !long || wholeStrip || Math.abs(n * step - now) <= 20)
  const src = source === 'crop' && crop ? `${BASE}/cases/${caseId}/crop.mp4` : `${BASE}/cases/${caseId}/video`

  return (
    <section aria-label="Confirm impact" className="max-w-4xl space-y-4">
      <div>
        <h2 className="text-lg font-semibold">When did the crash happen?</h2>
        <p className="text-sm text-slate-400">
          {auto === null
            ? 'No clear impact was detected automatically. Scrub to the moment of contact and set it manually.'
            : long && crop
              ? `This recording is ${fmt(info.duration_s)} long, so we cropped it to ${fmt(crop.start_s)}–${fmt(crop.end_s)} around the strongest jolt (${fmt(auto)}). Check it against the video, adjust if needed, then confirm.`
              : `We detected a sudden jolt at ${fmt(auto)}. Check it against the video, adjust if needed, then confirm.`}
        </p>
      </div>

      {cands.length > 1 && (
        <div aria-label="Possible crash moments" className="flex flex-wrap items-center gap-2 text-sm">
          <span className="text-slate-400">Possible crash moments:</span>
          {cands.map((c, k) => (
            <button key={c.t} type="button" onClick={() => seek(c.t)}
                    className={`rounded border px-2 py-1 font-mono ${Math.abs(now - c.t) < 0.5 ? 'border-amber-400 text-amber-200' : 'border-slate-700 text-slate-300 hover:bg-slate-800'}`}>
              {fmt(c.t)}{k === 0 ? ' · strongest' : ''}
            </button>
          ))}
        </div>
      )}

      <video
        key={src}
        ref={video} src={src} controls preload="metadata"
        onLoadedMetadata={(e) => {
          if (pendingSeek.current !== null) {
            e.currentTarget.currentTime = Math.max(0, pendingSeek.current - offset)
            pendingSeek.current = null
          }
        }}
        onTimeUpdate={(e) => setNow(e.currentTarget.currentTime + offset)}
        className="aspect-video max-h-[60vh] w-full rounded bg-black"
      />
      {crop && (
        <p className="text-xs text-slate-500">
          {source === 'crop'
            ? <>Showing the cropped excerpt. <button type="button" className="text-amber-300 underline underline-offset-2" onClick={() => { pendingSeek.current = now; setSource('full') }}>Show the full recording</button></>
            : <>Showing the full recording. <button type="button" className="text-amber-300 underline underline-offset-2" onClick={() => { pendingSeek.current = inCrop(now) ? now : crop.around_t; setSource('crop') }}>Back to the excerpt</button></>}
          {' '}The original file is kept untouched as evidence.
        </p>
      )}

      <div aria-label="Scrub strip" className="relative">
        <div className="flex gap-px overflow-x-auto pb-1">
          {strip.map((n) => {
            const t = n * step
            const active = now >= t && now < t + step
            return (
              <button
                key={n} type="button" onClick={() => seek(t)} aria-label={`Jump to ${fmt(t)}`}
                className={`relative shrink-0 ${active ? 'outline outline-2 outline-amber-400' : 'opacity-80 hover:opacity-100'}`}
              >
                <img src={`${BASE}/cases/${caseId}/thumbs/${n}`} alt="" loading="lazy" className="h-14 w-auto" />
                {auto !== null && auto >= t && auto < t + step && (
                  <span data-testid="auto-marker" className="absolute inset-x-0 bottom-0 bg-driverB px-1 text-center text-[10px] font-semibold text-white">
                    detected
                  </span>
                )}
              </button>
            )
          })}
        </div>
        {long && (
          <button type="button" onClick={() => setWholeStrip((w) => !w)} className="mt-1 text-xs text-slate-400 underline underline-offset-2">
            {wholeStrip ? 'Show only around the current moment' : `Show the whole recording (${info.thumbs.length} thumbnails)`}
          </button>
        )}
      </div>

      {needsView && view && (
        <section aria-label="Road camera view" className="space-y-2 rounded border border-amber-700/60 bg-slate-900 p-3">
          <h3 className="font-semibold text-amber-200">
            {layout?.kind === 'multi_view' ? 'This looks like an edited or broadcast video with several views' : 'This video has black bars'}
          </h3>
          <p className="text-sm text-slate-300">
            {layout?.kind === 'multi_view'
              ? 'Only the road-facing camera can be analysed. Drag the box around the view that looks out of the windshield at the road; interior or cab views are never used.'
              : 'Drag the box around the picture itself, without the bars.'}
            {' '}We suggested one from the panel edges ({layout?.reason}); check it.
          </p>
          <RoadViewPicker imageSrc={`${BASE}/cases/${caseId}/thumbs/0`} width={info.width} height={info.height}
                          value={view} onChange={setRoadView} />
        </section>
      )}

      <div className="flex flex-wrap items-center gap-3">
        {auto !== null && (
          <button
            type="button" disabled={busy} onClick={() => void confirm(auto)}
            className="rounded-sm bg-amber-400 px-4 py-2 text-sm font-semibold text-slate-950 disabled:opacity-40"
          >
            Use detected impact (t = {fmt(auto)})
          </button>
        )}
        <button
          type="button" disabled={busy} onClick={() => void confirm(video.current ? video.current.currentTime + offset : now)}
          className={`rounded-sm px-4 py-2 text-sm font-semibold disabled:opacity-40 ${auto === null ? 'bg-amber-400 text-slate-950' : 'border border-slate-600 hover:bg-slate-800'}`}
        >
          Set impact to current time ({fmt(now)})
        </button>
        {auto !== null && (
          <button type="button" onClick={() => seek(auto)} className="text-sm text-amber-300 underline underline-offset-2">
            Jump to detected moment
          </button>
        )}
      </div>
      {error && <p role="alert" className="text-sm text-red-300">{error}</p>}
    </section>
  )
}
