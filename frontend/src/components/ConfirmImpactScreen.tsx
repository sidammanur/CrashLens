import { useEffect, useRef, useState } from 'react'
import { api, BASE } from '../api'
import type { Status, VideoInfo } from '../types'

const fmt = (t: number) => `${t.toFixed(1)} s`

export function ConfirmImpactScreen({ caseId, onConfirmed }: { caseId: string; onConfirmed: (s: Status) => void }) {
  const [info, setInfo] = useState<VideoInfo | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [now, setNow] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const video = useRef<HTMLVideoElement>(null)

  useEffect(() => {
    let alive = true
    api.getVideoInfo(caseId)
      .then((v) => alive && setInfo(v))
      .catch((e: unknown) => alive && setLoadError(e instanceof Error ? e.message : String(e)))
    return () => { alive = false }
  }, [caseId])

  const seek = (t: number) => {
    if (video.current) video.current.currentTime = t
    setNow(t)
  }
  const confirm = async (t: number) => {
    setBusy(true)
    setError(null)
    try {
      onConfirmed(await api.postImpact(caseId, t))
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
      setBusy(false)
    }
  }

  if (loadError) return <p role="alert" className="text-red-300">Could not load the analysis: {loadError}</p>
  if (!info) return <p role="status" className="text-slate-400">Loading analysis…</p>

  const auto = info.impact.auto_t
  const strip = info.thumbs
  return (
    <section aria-label="Confirm impact" className="max-w-4xl space-y-4">
      <div>
        <h2 className="text-lg font-semibold">When did the crash happen?</h2>
        <p className="text-sm text-slate-400">
          {auto === null
            ? 'No clear impact was detected automatically. Scrub to the moment of contact and set it manually.'
            : `We detected a sudden jolt at ${fmt(auto)}. Check it against the video, adjust if needed, then confirm.`}
        </p>
      </div>

      <video
        ref={video} src={`${BASE}/cases/${caseId}/video`} controls preload="metadata"
        onTimeUpdate={(e) => setNow(e.currentTarget.currentTime)}
        className="aspect-video max-h-[60vh] w-full rounded bg-black"
      />

      <div aria-label="Scrub strip" className="relative">
        <div className="flex gap-px overflow-x-auto pb-1">
          {strip.map((_, n) => {
            const t = n / info.thumb_fps
            const active = now >= t && now < t + 1 / info.thumb_fps
            return (
              <button
                key={n} type="button" onClick={() => seek(t)} aria-label={`Jump to ${fmt(t)}`}
                className={`relative shrink-0 ${active ? 'outline outline-2 outline-amber-400' : 'opacity-80 hover:opacity-100'}`}
              >
                <img src={`${BASE}/cases/${caseId}/thumbs/${n}`} alt="" loading="lazy" className="h-14 w-auto" />
                {auto !== null && auto >= t && auto < t + 1 / info.thumb_fps && (
                  <span data-testid="auto-marker" className="absolute inset-x-0 bottom-0 bg-driverB px-1 text-center text-[10px] font-semibold text-white">
                    detected
                  </span>
                )}
              </button>
            )
          })}
        </div>
      </div>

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
          type="button" disabled={busy} onClick={() => void confirm(video.current?.currentTime ?? now)}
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
