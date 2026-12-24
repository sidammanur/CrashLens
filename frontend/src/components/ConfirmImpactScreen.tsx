import { useEffect, useRef, useState } from 'react'
import { Skeleton } from './ui'
import { api, BASE } from '../api'
import type { Layout, RoadView, Status, VideoInfo } from '../types'
import { clampView } from '../lib/roadView'
import { RoadViewPicker } from './RoadViewPicker'
import { plainError } from '../lib/plain'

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
        } else if (v.impact.auto_t != null) { // open on the detected moment
          setNow(v.impact.auto_t)
          pendingSeek.current = v.impact.auto_t
        }
      })
      .catch((e: unknown) => alive && setLoadError(plainError(e)))
    api.getLayout(caseId)
      .then((l) => { if (alive) setLayout(l) })
      .catch(() => { /* no layout check available: treat the frame as one camera view */ })
    return () => { alive = false }
  }, [caseId])

  if (loadError) return <p role="alert" className="text-bad">Could not load the analysis: {loadError}</p>
  if (!info) return <Skeleton label="Loading the analysis" className="aspect-video max-w-4xl" />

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
      setError(plainError(e))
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

  const nearAuto = auto !== null && Math.abs(now - auto) < 0.05
  const thumbAt = (t: number) => Math.max(0, Math.min(info.thumbs.length - 1, Math.round(t / step)))
  const others = cands.filter((c) => auto === null || Math.abs(c.t - auto) > 0.05)
  return (
    <section aria-label="Confirm impact" className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_300px]">
      <div className="min-w-0">
        <video
          key={src}
          ref={video} src={src} preload="metadata" muted playsInline aria-label="The clip"
          onLoadedMetadata={(e) => {
            if (pendingSeek.current !== null) {
              e.currentTarget.currentTime = Math.max(0, pendingSeek.current - offset)
              pendingSeek.current = null
            }
          }}
          onTimeUpdate={(e) => setNow(e.currentTarget.currentTime + offset)}
          className="aspect-video w-full border border-line2 bg-black"
        />
        <input type="range" className="lane-slider mt-1 block w-full" aria-label="Time in the clip" min={offset} max={offset + (source === 'crop' && crop ? crop.end_s - crop.start_s : info.duration_s)}
               step={1 / Math.max(1, info.fps)} value={now} aria-valuetext={`${fmt(now)}`}
               onChange={(e) => seek(Number(e.target.value))} />
        {others.length > 0 && (
          <div aria-label="Possible crash moments" className="mt-4 flex flex-wrap gap-3">
            {others.map((c) => (
              <button key={c.t} type="button" onClick={() => seek(c.t)} aria-label={fmt(c.t)}
                      className={`w-28 text-left ${Math.abs(now - c.t) < 0.5 ? 'outline outline-2 outline-accent' : 'opacity-80 hover:opacity-100'}`}>
                <img src={`${BASE}/cases/${caseId}/thumbs/${thumbAt(c.t)}`} alt="" loading="lazy" className="aspect-video w-full object-cover grayscale" />
                <span className="mt-1 block font-mono text-[13px] text-ink2">{fmt(c.t)}</span>
              </button>
            ))}
          </div>
        )}
        {long && (
          <div aria-label="Scrub strip" className="mt-4">
            <div className="flex gap-px overflow-x-auto pb-1">
              {strip.map((n) => {
                const t = n * step
                const active = now >= t && now < t + step
                return (
                  <button key={n} type="button" onClick={() => seek(t)} aria-label={`Jump to ${fmt(t)}`}
                          className={`relative shrink-0 ${active ? 'outline outline-2 outline-accent' : 'opacity-70 hover:opacity-100'}`}>
                    <img src={`${BASE}/cases/${caseId}/thumbs/${n}`} alt="" loading="lazy" className="h-12 w-auto grayscale" />
                    {auto !== null && auto >= t && auto < t + step && <span data-testid="auto-marker" className="absolute inset-x-0 bottom-0 bg-page/80 text-center text-[11px] text-accent-text">found</span>}
                  </button>
                )
              })}
            </div>
            <button type="button" onClick={() => setWholeStrip((w) => !w)} className="mt-1 min-h-[44px] text-[14px] text-ink2 underline underline-offset-4">
              {wholeStrip ? 'Show only around this moment' : `Show the whole recording (${info.thumbs.length} frames)`}
            </button>
          </div>
        )}
        {crop && (
          <p className="mt-3 text-[14px] text-ink2">
            {source === 'crop'
              ? <>Showing the part around the crash. <button type="button" className="min-h-[44px] underline underline-offset-4" onClick={() => { pendingSeek.current = now; setSource('full') }}>Show the full recording</button></>
              : <>Showing the full recording. <button type="button" className="min-h-[44px] underline underline-offset-4" onClick={() => { pendingSeek.current = inCrop(now) ? now : crop.around_t; setSource('crop') }}>Back to the crash</button></>}
            {' '}The original file is never changed.
          </p>
        )}
        {needsView && view && (
          <section aria-label="Road camera view" className="mt-6 space-y-2 border-t border-line pt-4">
            <h2 className="text-[17px] font-medium text-ink">
              {layout?.kind === 'multi_view' ? 'This video has several camera views' : 'This video has black bars'}
            </h2>
            <p className="text-[15px] text-ink2">
              {layout?.kind === 'multi_view'
                ? 'Drag the box around the view that looks out the windshield. Inside views are never used.'
                : 'Drag the box around the picture, without the bars.'}
            </p>
            <RoadViewPicker imageSrc={`${BASE}/cases/${caseId}/thumbs/0`} width={info.width} height={info.height}
                            value={view} onChange={setRoadView} />
          </section>
        )}
      </div>
      <div>
        <h1 className="font-serif text-[44px] font-normal leading-[1.05] tracking-[-0.02em] text-ink">
          {auto === null ? 'Find the moment they hit' : 'Is this when they hit?'}
        </h1>
        <p className="mt-5 font-mono text-[26px] text-accent-text">{fmt(now)}</p>
        <p className="mt-1 text-[15px] text-ink2">
          {auto === null ? 'Nothing stood out, so slide to the moment they touch.' : nearAuto ? 'The biggest jolt in the clip.' : 'Not where the biggest jolt was. That\'s fine if this is when they hit.'}
        </p>
        <button type="button" disabled={busy} onClick={() => { const v = video.current; void confirm(v && v.readyState >= 1 ? v.currentTime + offset : nearAuto && auto !== null ? auto : now) }}
                className="mt-6 min-h-[44px] rounded bg-ink px-5 text-[15px] font-medium text-page hover:bg-white disabled:bg-line2 disabled:text-ink3">
          {busy ? 'Saving…' : "That's it"}
        </button>
        {auto !== null && !nearAuto && (
          <button type="button" onClick={() => seek(auto)} className="mt-2 block min-h-[44px] text-[15px] text-ink2 underline underline-offset-4">Back to the jolt</button>
        )}
        {error && <p role="alert" className="mt-3 text-[15px] text-bad">{error}</p>}
      </div>
    </section>
  )
}
