import { useCallback, useEffect, useState } from 'react'
import { btn } from '../lib/ui'
import { api, BASE } from '../api'
import type { RenderInfo } from '../types'
import { plainError } from '../lib/plain'

const POLL_MS = 2000

/** Realistic replay rendered by Blender from the reconstructed scene (runs on the server, takes a few minutes). */
export function RenderPanel({ caseId }: { caseId: string }) {
  const [info, setInfo] = useState<RenderInfo | null>(null)
  const [view, setView] = useState<'chase' | 'aerial'>('chase')
  const [error, setError] = useState<string | null>(null)
  const [starting, setStarting] = useState(false)

  useEffect(() => {
    let alive = true
    let timer: ReturnType<typeof setTimeout> | undefined
    const tick = () =>
      api.getRender(caseId)
        .then((r) => {
          if (!alive) return
          setInfo(r)
          if (r.state === 'rendering') timer = setTimeout(tick, POLL_MS)
        })
        .catch(() => alive && setInfo(null))
    if (info === null || info.state === 'rendering') void tick()
    return () => { alive = false; if (timer) clearTimeout(timer) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [caseId, info?.state])

  const start = useCallback(async () => {
    setError(null)
    setStarting(true)
    try {
      setInfo(await api.postRender(caseId, view))
    } catch (e) {
      setError(plainError(e))
    } finally {
      setStarting(false)
    }
  }, [caseId, view])

  if (!info) return null
  const pct = Math.round(info.percent)
  return (
    <section aria-label="Realistic render" className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold">Realistic replay (Blender)</h3>
        {info.state !== 'rendering' && info.available !== false && (
          <div className="flex items-center gap-2">
            <select value={view} onChange={(e) => setView(e.target.value as 'chase' | 'aerial')} aria-label="Render camera"
                    className="rounded border border-slate-700 bg-slate-950 px-2 py-1">
              <option value="chase">Chase camera</option>
              <option value="aerial">Aerial camera</option>
            </select>
            <button type="button" onClick={() => void start()} disabled={starting} className={btn('secondary', 'sm')}>
              {starting ? 'Starting…' : info.state === 'done' ? 'Render again' : 'Render'}
            </button>
          </div>
        )}
      </div>
      {info.available === false && <p className="text-slate-400">Blender isn’t installed on the server, so realistic renders are unavailable.</p>}
      {info.state === 'none' && info.available !== false && (
        <p className="text-slate-400">Renders the reconstructed scene with lit signals, lane markings and real vehicle models. Takes a few minutes.</p>
      )}
      {info.state === 'rendering' && (
        <div className="space-y-1">
          <div role="progressbar" aria-label="Render progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}
               className="h-2 overflow-hidden rounded-sm bg-slate-800">
            <div className="h-full bg-amber-400" style={{ width: `${pct}%` }} />
          </div>
          <p className="text-slate-400">{info.message} · {pct}%</p>
        </div>
      )}
      {info.state === 'failed' && <p role="alert" className="text-red-300">{info.message}</p>}
      {info.state === 'done' && (
        <video key={info.updated_at ?? 'r'} controls playsInline src={`${BASE}/cases/${caseId}/render.mp4?v=${encodeURIComponent(info.updated_at ?? '')}`}
               className="aspect-video w-full rounded bg-black" aria-label="Blender render of the reconstructed crash" />
      )}
      {error && <p role="alert" className="text-red-300">{error}</p>}
    </section>
  )
}
