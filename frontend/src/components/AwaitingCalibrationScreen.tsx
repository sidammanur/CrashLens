import { useEffect, useState } from 'react'
import { api, BASE } from '../api'
import type { FramesManifest } from '../types'

export function AwaitingCalibrationScreen({ caseId, sha, onAdjust }: { caseId: string; sha: string | null; onAdjust: () => void }) {
  const [m, setM] = useState<FramesManifest | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    let alive = true
    api.getFramesInfo(caseId)
      .then((f) => alive && setM(f))
      .catch((e: unknown) => alive && setError(e instanceof Error ? e.message : String(e)))
    return () => { alive = false }
  }, [caseId])

  if (error) return <p role="alert" className="text-red-300">Could not load frames: {error}</p>
  if (!m) return <p role="status" className="text-slate-400">Loading frames…</p>

  const n = m.frames.length
  const impactIdx = Math.min(n - 1, Math.max(0, Math.round(m.impact_t_clip * m.fps)))
  const picks = [
    { label: 'First frame', i: 0 },
    { label: 'Impact', i: impactIdx },
    { label: 'Last frame', i: n - 1 },
  ]
  return (
    <section aria-label="Awaiting calibration" className="max-w-4xl space-y-5">
      <div>
        <h2 className="text-lg font-semibold">{n} frames are ready</h2>
        <p className="text-sm text-slate-400">
          Extracted at {m.fps} fps from {m.clip_start_s.toFixed(1)} s to {(m.clip_start_s + n / m.fps).toFixed(1)} s of your video
          (source {m.source_fps.toFixed(1)} fps). Impact is at {m.impact_t_clip.toFixed(1)} s into this window.
        </p>
      </div>
      <ul className="grid gap-3 sm:grid-cols-3">
        {picks.map((p) => (
          <li key={p.label}>
            <img src={`${BASE}/cases/${caseId}/frames/${p.i}`} alt={`${p.label} (frame ${p.i})`} className="w-full rounded bg-slate-900" />
            <p className="mt-1 text-xs text-slate-400">{p.label} · frame {p.i} · t = {(p.i / m.fps).toFixed(1)} s</p>
          </li>
        ))}
      </ul>
      <p className="max-w-xl rounded border border-slate-700 bg-slate-900 p-3 text-sm text-slate-300">
        Next step: calibration (the 4-point road tool) arrives in the next slice. Nothing has been detected or
        reconstructed yet, so there is no 3D scene or fault result for this case.
      </p>
      {sha && <p className="break-all text-xs text-slate-500">Evidence SHA-256 <span className="font-mono text-slate-300">{sha}</span></p>}
      <button type="button" onClick={onAdjust} className="text-sm text-amber-300 underline underline-offset-2">
        Change the impact time
      </button>
    </section>
  )
}
