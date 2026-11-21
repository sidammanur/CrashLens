import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { api, BASE } from '../api'
import type { Detections, FramesManifest, OtherVehiclePick, Status } from '../types'

const WIDTHS = [
  { m: 3.66, label: '12 ft lane — highway / arterial (3.66 m)' },
  { m: 3.35, label: '11 ft lane — most city streets (3.35 m)' },
  { m: 3.05, label: '10 ft lane — narrow street (3.05 m)' },
]
const LENGTHS = [
  { m: 12.19, label: 'Start of one dash → start of the next (40 ft, 12.19 m)' },
  { m: 3.05, label: 'One dash (10 ft, 3.05 m)' },
  { m: 9.14, label: 'Gap between two dashes (30 ft, 9.14 m)' },
]
const CORNERS = ['near-left', 'near-right', 'far-right', 'far-left'] as const
const VEHICLES = new Set(['car', 'truck', 'bus', 'motorcycle'])

type Pt = [number, number]

function initialPoints(w: number, h: number): Pt[] {
  return [[0.38 * w, 0.82 * h], [0.62 * w, 0.82 * h], [0.55 * w, 0.62 * h], [0.45 * w, 0.62 * h]]
}

interface Props {
  caseId: string
  sha: string | null
  onSubmitted: (s: Status) => void
  onAdjustImpact: () => void
}

/** Step 2 of the plan's UI: a 4-point road rectangle (the homography) plus a tap on the other vehicle. */
export function CalibrationScreen({ caseId, sha, onSubmitted, onAdjustImpact }: Props) {
  const [m, setM] = useState<FramesManifest | null>(null)
  const [dets, setDets] = useState<Detections | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [frame, setFrame] = useState(0)
  const [points, setPoints] = useState<Pt[] | null>(null)
  const [width, setWidth] = useState(3.66)
  const [length, setLength] = useState(12.19)
  const [pick, setPick] = useState<OtherVehiclePick | null>(null)
  const [busy, setBusy] = useState(false)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const svg = useRef<SVGSVGElement | null>(null)
  const drag = useRef<number | null>(null)

  useEffect(() => {
    let alive = true
    Promise.all([api.getFramesInfo(caseId), api.getDetections(caseId)])
      .then(async ([f, d]) => {
        if (!alive) return
        setM(f)
        setDets(d)
        try {
          const prev = await api.getCalibration(caseId) // re-calibrating: start from the last clicks
          if (!alive) return
          setPoints(prev.points as Pt[])
          setWidth(prev.width_m)
          setLength(prev.length_m)
          setPick(prev.other)
        } catch {
          if (alive) setPoints(initialPoints(d.width, d.height))
        }
      })
      .catch((e: unknown) => alive && setError(e instanceof Error ? e.message : String(e)))
    return () => { alive = false }
  }, [caseId])

  const toFrame = useCallback((clientX: number, clientY: number): Pt | null => {
    const el = svg.current
    if (!el || !dets) return null
    const r = el.getBoundingClientRect()
    if (r.width === 0 || r.height === 0) return null
    const u = ((clientX - r.left) / r.width) * dets.width
    const v = ((clientY - r.top) / r.height) * dets.height
    return [Math.min(dets.width, Math.max(0, u)), Math.min(dets.height, Math.max(0, v))]
  }, [dets])

  const move = (k: number, p: Pt) => setPoints((ps) => (ps ? ps.map((q, i) => (i === k ? p : q)) : ps))

  const vehicleBoxes = useMemo(() => {
    if (!dets) return []
    const tracked = new Set(dets.tracks.map((t) => t.track))
    return (dets.frames[frame]?.objects ?? []).filter((o) => VEHICLES.has(o.cls) && tracked.has(o.track))
  }, [dets, frame])

  if (error) return <p role="alert" className="text-red-300">Could not load the frames: {error}</p>
  if (!m || !dets || !points) return <p role="status" className="text-slate-400">Loading frames and detections…</p>

  const n = m.frames.length
  const impactIdx = Math.min(n - 1, Math.max(0, Math.round(m.impact_t_clip * m.fps)))
  const picked = pick && pick.frame === frame
  const submit = async () => {
    setBusy(true)
    setSubmitError(null)
    try {
      onSubmitted(await api.postCalibration(caseId, { points, width_m: width, length_m: length, other: pick }))
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : String(e))
      setBusy(false)
    }
  }
  const onKey = (k: number) => (e: React.KeyboardEvent) => {
    const step = e.shiftKey ? 10 : 1
    const d: Record<string, Pt> = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }
    const dv = d[e.key]
    if (!dv) return
    e.preventDefault()
    move(k, [points[k][0] + dv[0], points[k][1] + dv[1]])
  }

  return (
    <section aria-label="Calibrate the road" className="space-y-5">
      <div className="max-w-3xl">
        <h2 className="text-lg font-semibold">Calibrate the road and pick the other vehicle</h2>
        <p className="text-sm text-slate-400">
          {dets.tracks.length} vehicle track{dets.tracks.length === 1 ? '' : 's'} found by the detector. Drag the four
          corners onto <strong className="text-slate-200">one lane of your road</strong>: its left and right lane lines, from
          the start of the nearest dash to the start of the next one. A known rectangle on the road is what turns pixels
          into metres. Then tap the other vehicle (a box) on any frame.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="min-w-0 space-y-3">
          <div className="relative w-full overflow-hidden rounded-lg border border-slate-800 bg-black"
               style={{ aspectRatio: `${dets.width} / ${dets.height}` }}>
            <img src={`${BASE}/cases/${caseId}/frames/${frame}`} alt={`Frame ${frame}`} className="absolute inset-0 h-full w-full select-none" draggable={false} />
            <svg
              ref={svg}
              viewBox={`0 0 ${dets.width} ${dets.height}`}
              preserveAspectRatio="none"
              className="absolute inset-0 h-full w-full touch-none"
              onPointerMove={(e) => {
                if (drag.current === null) return
                const p = toFrame(e.clientX, e.clientY)
                if (p) move(drag.current, p)
              }}
              onPointerUp={() => { drag.current = null }}
              onPointerLeave={() => { drag.current = null }}
              aria-label="Calibration overlay"
            >
              {vehicleBoxes.map((o) => {
                const sel = picked && pick && pick.u >= o.bbox[0] && pick.u <= o.bbox[2] && pick.v >= o.bbox[1] && pick.v <= o.bbox[3]
                return (
                  <g key={`${o.track}-${o.bbox[0]}`}>
                    <rect
                      x={o.bbox[0]} y={o.bbox[1]} width={o.bbox[2] - o.bbox[0]} height={o.bbox[3] - o.bbox[1]}
                      fill={sel ? 'rgba(239,68,68,0.18)' : 'rgba(148,163,184,0.06)'}
                      stroke={sel ? '#ef4444' : '#94a3b8'} strokeWidth={sel ? 3 : 1.5} vectorEffect="non-scaling-stroke"
                      className="cursor-pointer"
                      role="button"
                      aria-label={`Vehicle track ${o.track} (${o.cls}) — mark as the other vehicle`}
                      onClick={() => setPick({ frame, u: (o.bbox[0] + o.bbox[2]) / 2, v: (o.bbox[1] + o.bbox[3]) / 2 })}
                    />
                    <text x={o.bbox[0] + 4} y={o.bbox[1] - 6} fill={sel ? '#fca5a5' : '#cbd5e1'} fontSize={dets.height / 36}
                          className="pointer-events-none font-mono">{sel ? 'B' : `#${o.track}`}</text>
                  </g>
                )
              })}
              <polygon points={points.map((p) => p.join(',')).join(' ')} fill="rgba(251,191,36,0.16)" stroke="#fbbf24"
                       strokeWidth={2} vectorEffect="non-scaling-stroke" className="pointer-events-none" />
              {points.map((p, k) => (
                <g key={CORNERS[k]}>
                  <circle
                    cx={p[0]} cy={p[1]} r={dets.height / 55}
                    fill="#fbbf24" stroke="#111827" strokeWidth={2} vectorEffect="non-scaling-stroke"
                    className="cursor-grab focus:outline-none"
                    tabIndex={0}
                    role="slider"
                    aria-label={`${CORNERS[k]} corner`}
                    aria-valuetext={`${Math.round(p[0])}, ${Math.round(p[1])}`}
                    onPointerDown={(e) => { drag.current = k; (e.target as Element).setPointerCapture?.(e.pointerId) }}
                    onKeyDown={onKey(k)}
                  />
                  <text x={p[0] + dets.height / 40} y={p[1] - dets.height / 50} fill="#fde68a" fontSize={dets.height / 40}
                        className="pointer-events-none font-mono">{CORNERS[k]}</text>
                </g>
              ))}
            </svg>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <label className="flex flex-1 items-center gap-2">
              <span className="shrink-0 text-slate-400">Frame</span>
              <input type="range" min={0} max={n - 1} value={frame} onChange={(e) => setFrame(Number(e.target.value))}
                     aria-label="Frame" className="flex-1 accent-amber-400" />
              <span className="w-28 shrink-0 font-mono tabular-nums text-slate-300">{frame} · t={(frame / m.fps).toFixed(1)} s</span>
            </label>
            <button type="button" onClick={() => setFrame(0)} className="rounded border border-slate-700 px-2 py-1 hover:bg-slate-800">First</button>
            <button type="button" onClick={() => setFrame(impactIdx)} className="rounded border border-slate-700 px-2 py-1 hover:bg-slate-800">Impact</button>
          </div>
        </div>

        <aside className="space-y-4 text-sm">
          <label className="block space-y-1">
            <span className="text-slate-300">Lane width (between the two lines)</span>
            <select value={width} onChange={(e) => setWidth(Number(e.target.value))} aria-label="Lane width"
                    className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1.5">
              {WIDTHS.map((w) => <option key={w.m} value={w.m}>{w.label}</option>)}
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-slate-300">Rectangle length (along the lane)</span>
            <select value={length} onChange={(e) => setLength(Number(e.target.value))} aria-label="Rectangle length"
                    className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1.5">
              {LENGTHS.map((l) => <option key={l.m} value={l.m}>{l.label}</option>)}
            </select>
          </label>
          <div className="rounded border border-slate-800 bg-slate-900 p-3">
            <p className="font-medium text-slate-200">Other vehicle (B)</p>
            <p className="text-slate-400" aria-live="polite">
              {pick
                ? `Tapped on frame ${pick.frame}.`
                : 'Not picked — the vehicle largest in frame just before impact will be used.'}
            </p>
            {pick && (
              <button type="button" onClick={() => setPick(null)} className="mt-1 text-amber-300 underline underline-offset-2">Clear</button>
            )}
          </div>
          <p className="text-xs text-slate-500">
            US lane lines: dashes are 10 ft long with 30 ft gaps, so dash-start to dash-start is 40 ft. Use the nearest full
            cycle — a bigger, closer rectangle gives a more accurate scale.
          </p>
          {submitError && <p role="alert" className="text-red-300">{submitError}</p>}
          <button type="button" onClick={() => void submit()} disabled={busy}
                  className="w-full rounded bg-amber-400 px-3 py-2 font-semibold text-slate-950 disabled:opacity-60">
            {busy ? 'Starting…' : 'Reconstruct the crash'}
          </button>
          <button type="button" onClick={onAdjustImpact} className="text-amber-300 underline underline-offset-2">
            Change the impact time
          </button>
          {sha && <p className="break-all text-xs text-slate-500">Evidence SHA-256 <span className="font-mono text-slate-300">{sha}</span></p>}
        </aside>
      </div>
    </section>
  )
}
