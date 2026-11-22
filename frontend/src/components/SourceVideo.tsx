import { useEffect, useRef } from 'react'
import { BASE } from '../api'
import { useReplay } from '../store'

/** The original dashcam video, kept in step with the replay clock (video time = replay t + clip offset). */
export function SourceVideo({ caseId, offset }: { caseId: string; offset: number }) {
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
    const want = t + offset
    // Small drift is fine while playing; correct when scrubbing or once it drifts noticeably.
    if (Math.abs(v.currentTime - want) > (playing ? 0.2 : 0.04)) v.currentTime = want
  }, [t, offset, playing])

  return (
    <figure className="overflow-hidden rounded-lg border border-slate-800 bg-slate-900">
      <video ref={ref} src={`${BASE}/cases/${caseId}/video`} muted playsInline preload="auto"
             className="aspect-video w-full bg-black" aria-label="Original dashcam video, synced to the replay" />
      <figcaption className="px-3 py-1.5 text-xs text-slate-400">Original video (the evidence), kept in step with the replay</figcaption>
    </figure>
  )
}
