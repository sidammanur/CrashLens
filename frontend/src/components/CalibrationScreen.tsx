import { LanesField } from './LanesPanel'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Skeleton } from './ui'
import { usePageMeta } from '../lib/pageMeta'
import { btn } from '../lib/ui'
import { api, BASE } from '../api'
import { useVehicleTypes } from '../lib/vehicleTypes'
import type { CalibrationCheck, Candidates, Detections, FramesManifest, OtherTypeSuggestion, OtherVehiclePick, Status } from '../types'
import { OtherTypePicker, type TypeSource } from './OtherTypePicker'
import { plainError } from '../lib/plain'
import { clearestView } from '../lib/clearestView'

const WIDTHS = [
  { m: 3.66, label: 'US highway or arterial, 12 ft (3.66 m)' },
  { m: 3.35, label: 'US city street, 11 ft (3.35 m)' },
  { m: 3.05, label: 'US narrow street, 10 ft (3.05 m)' },
  { m: 3.75, label: 'Motorway in China or Europe (3.75 m)' },
]
const LENGTHS = [
  { m: 12.19, label: 'US: one dash plus one gap, 40 ft (12.19 m)' },
  { m: 15.0, label: 'China or Europe motorway: 6 m dash + 9 m gap (15 m)' },
  { m: 3.05, label: 'US: one dash only, 10 ft (3.05 m)' },
]
const LENSES = [90, 110, 130, 150]
const CORNERS = ['near-left', 'near-right', 'far-right', 'far-left'] as const
const VEHICLES = new Set(['car', 'truck', 'bus', 'motorcycle'])

type Pt = [number, number]
type CornerState = 'pending' | 'snapped' | 'kept' | 'missed'

// How each corner handle is drawn (docs/redesign/kit/mockup/local-lane.html: a dark disc, an amber ring, a light cross)
// and described. Off the paint: a dashed red ring, so it isn't told by colour alone; the instruction says so too.
const MARK: Record<CornerState, { stroke: string; width: number; dash?: string; ring: string; text: string; label: string }> = {
  pending: { stroke: '#F0A532', width: 1.5, ring: 'border-line2', text: 'text-ink2', label: 'checking' },
  snapped: { stroke: '#F0A532', width: 1.5, ring: 'border-panel', text: 'text-ink2', label: 'on the paint' },
  kept: { stroke: '#F0A532', width: 2.5, ring: 'border-accent', text: 'text-accent-text', label: 'kept your click' },
  missed: { stroke: '#F0766A', width: 2.5, dash: '4 3', ring: 'border-bad', text: 'text-bad', label: 'not on the paint' },
}

/** A collapsible group of the calibration panel. */
function Section({ title, open = true, children }: { title: string; open?: boolean; children: React.ReactNode }) {
  return (
    <details open={open} className="acc [&>summary]:py-4 [&>summary]:text-base">
      <summary className="px-1">{title}</summary>
      <div role="group" aria-label={title} className="space-y-3 px-3 pb-3">{children}</div>
    </details>
  )
}

function initialPoints(w: number, h: number): Pt[] {
  return [[0.38 * w, 0.82 * h], [0.62 * w, 0.82 * h], [0.55 * w, 0.62 * h], [0.45 * w, 0.62 * h]]
}

interface Props {
  caseId: string
  sha: string | null
  onSubmitted: (s: Status) => void
  onAdjustImpact: () => void
  /** which of the two steps shows: the lane, then the other vehicle (the step bar lights only that one) */
  onStep?: (step: 'lane' | 'other') => void
}

/** Step 2 of the plan's UI: a 4-point road rectangle (the homography) plus a tap on the other vehicle. */
// eslint-disable-next-line @typescript-eslint/no-unused-vars -- the hash is shown in Technical details, not here
export function CalibrationScreen({ caseId, sha: _sha, onSubmitted, onAdjustImpact, onStep }: Props) {
  const [m, setM] = useState<FramesManifest | null>(null)
  usePageMeta('Mark your lane', 'Place four corners on your lane’s painted lines, then pick the other car.')
  const [dets, setDets] = useState<Detections | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [frame, setFrame] = useState(0)
  const [points, setPoints] = useState<Pt[] | null>(null)
  const [width, setWidth] = useState(3.66)
  const [length, setLength] = useState(12.19)
  const [mode, setMode] = useState<'dashes' | 'width_only'>('dashes')
  const [hfov, setHfov] = useState<number | null>(null) // null: from the camera type chosen at upload
  const [step, setStep] = useState<'lane' | 'other'>('lane') // two steps: the lane first, then the other vehicle
  useEffect(() => { onStep?.(step) }, [step, onStep])
  const [leftLine, setLeftLine] = useState<'lane' | 'centre' | 'unknown'>('unknown')
  const [scaleFromOverlay, setScaleFromOverlay] = useState(false)
  const [pick, setPick] = useState<OtherVehiclePick | null>(null)
  const types = useVehicleTypes()
  // track: the vehicle the type was chosen for (undefined: restored from the saved calibration, before a suggestion)
  const [otherType, setOtherType] = useState<{ type: string; source: TypeSource; track?: number } | null>(null)
  const [suggestion, setSuggestion] = useState<OtherTypeSuggestion | null>(null)
  const [autoPicked, setAutoPicked] = useState(false)
  const [cands, setCands] = useState<Candidates | null>(null)
  const [check, setCheck] = useState<CalibrationCheck | null>(null)
  const [kept, setKept] = useState<boolean[]>([false, false, false, false]) // corners the user confirmed by hand
  const [lanes, setLanes] = useState<number | null>(null) // lanes in A's direction: suggested from the paint until the user picks
  const [lanesPicked, setLanesPicked] = useState(false)
  const [busy, setBusy] = useState(false)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const svg = useRef<SVGSVGElement | null>(null)
  const drag = useRef<number | null>(null)
  const [zoom, setZoom] = useState<number | null>(null) // the corner being dragged, shown up close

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
          if (!prev) setPoints(initialPoints(d.width, d.height)) // first calibration: default corners
          else {
            setPoints(prev.points as Pt[])
            setWidth(prev.width_m)
            setLength(prev.length_m)
            setPick(prev.other)
            if (prev.other_type) setOtherType({ type: prev.other_type, source: prev.other_type_source ?? 'suggested' })
            if (prev.left_line) setLeftLine(prev.left_line)
            if (prev.confirmed?.length === 4) setKept(prev.confirmed)
            if (prev.lanes_per_dir) { setLanes(prev.lanes_per_dir); setLanesPicked(true) }
          }
        } catch {
          if (alive) setPoints(initialPoints(d.width, d.height))
        }
        try {
          const c = await api.getCandidates(caseId) // which vehicle is plausibly the other party
          if (!alive) return
          setCands(c)
          const only = c.candidates.find((x) => x.plausible)
          if (!c.tap_required && only) { // suggested on the frame where it is seen clearest before the crash
            const seen = clearestView(d.frames, only.track, c.impact_frame - 3) ?? { frame: only.last_frame, bbox: only.bbox }
            setPick((p) => p ?? { frame: seen.frame, u: (seen.bbox[0] + seen.bbox[2]) / 2, v: (seen.bbox[1] + seen.bbox[3]) / 2 })
            setAutoPicked(true)
          }
        } catch { /* no ranking available: the user taps the other vehicle */ }
      })
      .catch((e: unknown) => alive && setError(plainError(e)))
    return () => { alive = false }
  }, [caseId])

  useEffect(() => { // B's suggested type for the picked vehicle; a type the user chose is kept
    if (!pick) { setSuggestion(null); return }
    let alive = true
    api.getOtherType(caseId, pick).then((sg) => {
      if (!alive) return
      setSuggestion(sg)
      setOtherType((cur) => (cur?.source === 'user' && (cur.track === undefined || cur.track === sg.track)
        ? { ...cur, track: sg.track } : { type: sg.type, source: 'suggested', track: sg.track }))
    }).catch(() => { if (alive) setSuggestion(null) })
    return () => { alive = false }
  }, [caseId, pick])

  useEffect(() => { // live feedback: which corners snap onto lane paint, and why not (debounced)
    if (!points) return
    const h = setTimeout(() => {
      api.checkCalibration(caseId, { points, width_m: width, length_m: length, other: null, frame, left_line: leftLine })
        .then(setCheck).catch(() => setCheck(null))
    }, 300)
    return () => clearTimeout(h)
  }, [caseId, points, frame, width, length, leftLine])

  useEffect(() => { // the suggestion fills the field until the user picks a count themselves
    if (!lanesPicked && check?.lanes) setLanes(check.lanes.suggested)
  }, [check, lanesPicked])

  const toFrame = useCallback((clientX: number, clientY: number): Pt | null => {
    const el = svg.current
    if (!el || !dets) return null
    const r = el.getBoundingClientRect()
    if (r.width === 0 || r.height === 0) return null
    const u = ((clientX - r.left) / r.width) * dets.width
    const v = ((clientY - r.top) / r.height) * dets.height
    return [Math.min(dets.width, Math.max(0, u)), Math.min(dets.height, Math.max(0, v))]
  }, [dets])

  const move = (k: number, p: Pt) => {
    setPoints((ps) => (ps ? ps.map((q, i) => (i === k ? p : q)) : ps))
    setKept((ks) => (ks[k] ? ks.map((x, i) => (i === k ? false : x)) : ks)) // a moved corner is a new click
  }

  const plausible = useMemo(() => new Map((cands?.candidates ?? []).filter((c) => c.plausible).map((c, k) => [c.track, k + 1])), [cands])
  const vehicleBoxes = useMemo(() => {
    if (!dets) return []
    const tracked = new Set(dets.tracks.map((t) => t.track))
    return (dets.frames[frame]?.objects ?? []).filter((o) => VEHICLES.has(o.cls) && tracked.has(o.track))
  }, [dets, frame])

  if (error) return <p role="alert" className="text-bad">Could not load the frames: {error}</p>
  if (!m || !dets || !points)
    return (
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
        <Skeleton label="Loading frames and detections" className="aspect-video" />
        <Skeleton label="Loading the calibration panel" className="h-96" />
      </div>
    )

  const n = m.frames.length
  const impactIdx = Math.min(n - 1, Math.max(0, Math.round(m.impact_t_clip * m.fps)))
  const picked = pick && pick.frame === frame
  const submit = async () => {
    setBusy(true)
    setSubmitError(null)
    try {
      onSubmitted(await api.postCalibration(caseId, { points, width_m: width, length_m: length, other: pick, frame, mode, hfov_deg: hfov, left_line: leftLine, lanes_per_dir: lanes, confirmed: kept, scale_from_overlay: scaleFromOverlay, other_type: pick ? otherType?.type ?? null : null, other_type_source: pick ? otherType?.source ?? null : null }))
    } catch (e) {
      setSubmitError(plainError(e))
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

  const status = (k: number): CornerState => {
    const c = check?.corners[k]
    if (!c) return 'pending'
    return c.snapped ? 'snapped' : kept[k] ? 'kept' : 'missed'
  }
  const onHood = (k: number) => dets.hood_row != null && points[k][1] >= dets.hood_row + 0.03 * dets.height
  const anyOff = [0, 1, 2, 3].some((k) => status(k) === 'missed' || status(k) === 'kept')
  const afterCrash = frame >= impactIdx - 3
  // One instruction at a time (brief section 6): the first corner that still needs placing, then the other vehicle.
  const SIDE = ['left', 'right', 'right', 'left'] as const
  const nextCorner = [0, 1, 2, 3].find((k) => onHood(k) || status(k) === 'missed')
  const instruction = afterCrash ? (step === 'other' ? 'Pick a moment before the crash, where the other car is in view.' : 'Pick a moment before the crash, where your lane is clear.')
    : step === 'other' ? (!pick ? "Tap the other car's box on any frame." : autoPicked ? 'The boxed car is the best guess.' : 'Ready when you are.')
    : nextCorner !== undefined
      ? (onHood(nextCorner) ? `Move ${nextCorner + 1} up off your hood, onto the road.`
        : status(nextCorner) === 'missed' ? `${nextCorner + 1} is off the paint. Drag it onto the ${SIDE[nextCorner]} line${nextCorner < 2 ? ', just above your hood' : ' farther out'}.`
          : nextCorner < 2 ? `Drag ${nextCorner + 1} onto the ${SIDE[nextCorner]} line, just above your hood.`
            : `Drag ${nextCorner + 1} onto the ${SIDE[nextCorner]} line farther out, where the next dash starts.`)
      : step === 'lane' ? 'Two corners up close, two farther out, all on the paint.'
        : !pick ? "Tap the other car's box on any frame." : 'Ready when you are.'
  // the picture fits the viewport under the top bar, steps, heading and scrubber (sticky, never scrolled away)
  const videoWidth = `min(100%, calc((100vh - 200px) * ${dets.width / dets.height}))`

  return (
    <section aria-label="Calibrate the road" className="space-y-3">
      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_300px] lg:items-start">
        <div className="min-w-0 space-y-2 lg:sticky lg:top-[100px]">
          <div className="relative overflow-hidden border border-line2 bg-black"
               style={{ aspectRatio: `${dets.width} / ${dets.height}`, width: videoWidth }}>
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
              onPointerUp={() => { drag.current = null; setZoom(null) }}
              onPointerLeave={() => { drag.current = null; setZoom(null) }}
              aria-label="Calibration overlay"
            >
              {step === 'other' && vehicleBoxes.map((o, n) => {
                const sel = picked && pick && pick.u >= o.bbox[0] && pick.u <= o.bbox[2] && pick.v >= o.bbox[1] && pick.v <= o.bbox[3]
                return (
                  <g key={`${o.track}-${o.bbox[0]}`}>
                    <rect
                      x={o.bbox[0]} y={o.bbox[1]} width={o.bbox[2] - o.bbox[0]} height={o.bbox[3] - o.bbox[1]}
                      fill={sel ? 'rgba(240,165,50,0.18)' : 'rgba(232,235,229,0.05)'}
                      stroke={sel ? '#F0A532' : '#8B948C'} strokeWidth={sel ? 3 : 1.5} vectorEffect="non-scaling-stroke"
                      className="cursor-pointer focus:outline-none focus-visible:stroke-[#F5B955]"
                      role="button" tabIndex={0} aria-pressed={!!sel}
                      aria-label={`Vehicle ${n + 1} (${o.cls}): this is the other car`}
                      strokeDasharray={!sel && plausible.has(o.track) ? '8 5' : undefined}
                      onClick={() => { setPick({ frame, u: (o.bbox[0] + o.bbox[2]) / 2, v: (o.bbox[1] + o.bbox[3]) / 2 }); setAutoPicked(false) }}
                      onKeyDown={(e) => {
                        if (e.key !== 'Enter' && e.key !== ' ') return
                        e.preventDefault()
                        setPick({ frame, u: (o.bbox[0] + o.bbox[2]) / 2, v: (o.bbox[1] + o.bbox[3]) / 2 }); setAutoPicked(false)
                      }}
                    />
                    <text x={o.bbox[0] + 4} y={o.bbox[1] - 6} fill={sel ? '#F5B955' : plausible.has(o.track) ? '#E8EBE5' : '#A9B1AA'} fontSize={dets.height / 36}
                          className="pointer-events-none font-sans">{sel ? 'B' : plausible.has(o.track) ? `${n + 1}, suggested` : `${n + 1}`}</text>
                  </g>
                )
              })}
              {step === 'lane' && dets.hood_row != null && (
                <g className="pointer-events-none">
                  <rect x={0} y={dets.hood_row} width={dets.width} height={dets.height - dets.hood_row} fill="rgba(15,14,12,0.45)" />
                  <text x={8} y={dets.hood_row + dets.height / 24} fill="#f6f3ec" fontSize={dets.height / 30}>your hood: not road</text>
                </g>
              )}
              {step === 'lane' && <polygon points={points.map((p) => p.join(',')).join(' ')} fill="rgba(110,85,36,0.45)" stroke="#F0A532"
                       strokeWidth={1.5} vectorEffect="non-scaling-stroke" className="pointer-events-none" />}
              {step === 'lane' && points.map((p, k) => {
                const st = status(k)
                return (
                  <g key={CORNERS[k]}>
                    <circle
                      cx={p[0]} cy={p[1]} r={dets.height / 42}
                      fill="rgba(11,12,11,0.7)" stroke={MARK[st].stroke} strokeWidth={MARK[st].width} strokeDasharray={MARK[st].dash}
                      vectorEffect="non-scaling-stroke"
                      className="cursor-grab focus:outline-none"
                      tabIndex={0}
                      role="slider"
                      data-status={st}
                      aria-label={`${CORNERS[k]} corner`}
                      aria-valuetext={`${Math.round(p[0])}, ${Math.round(p[1])}; ${MARK[st].label}`}
                      onPointerDown={(e) => { drag.current = k; setZoom(k); (e.target as Element).setPointerCapture?.(e.pointerId) }}
                      onKeyDown={onKey(k)}
                    />
                    {/* the light cross marks the exact point */}
                    <path className="pointer-events-none" stroke="#E8EBE5" strokeWidth={1.5} vectorEffect="non-scaling-stroke"
                          d={`M${p[0] - dets.height / 110} ${p[1]}H${p[0] + dets.height / 110}M${p[0]} ${p[1] - dets.height / 110}V${p[1] + dets.height / 110}`} />
                  </g>
                )
              })}
            </svg>
            {step === 'lane' && zoom !== null && (
              <div aria-hidden="true" className="pointer-events-none absolute right-2 top-2 h-40 w-40 overflow-hidden border border-accent bg-black"
                   style={points[zoom][0] > dets.width / 2 ? { left: 8, right: 'auto' } : undefined}>
                <img src={`${BASE}/cases/${caseId}/frames/${frame}`} alt="" draggable={false} className="absolute max-w-none"
                     style={{ width: dets.width * 2, height: dets.height * 2, left: 80 - points[zoom][0] * 2, top: 80 - points[zoom][1] * 2 }} />
                <span className="absolute left-1/2 top-0 h-full w-px bg-accent" />
                <span className="absolute left-0 top-1/2 h-px w-full bg-accent" />
              </div>
            )}
          </div>
          {step === 'lane' && <p className="text-[14px] text-ink2">Zoom in for the far two. They matter most.</p>}
          <div className="flex flex-wrap items-center gap-3 text-sm" style={{ width: videoWidth }}>
            <label className="flex flex-1 items-center gap-2">
              <span className="shrink-0 text-ink2">Frame</span>
              <input type="range" min={0} max={n - 1} value={frame} onChange={(e) => setFrame(Number(e.target.value))}
                     aria-label="Frame" className="lane-slider flex-1" />
              <span className="w-28 shrink-0 font-mono tabular-nums text-ink2">{frame}, t={(frame / m.fps).toFixed(1)} s</span>
            </label>
            <button type="button" onClick={() => setFrame(0)} className={btn('secondary', 'sm')}>First</button>
            <button type="button" onClick={() => setFrame(impactIdx)} className={btn('secondary', 'sm')}>Impact</button>
          </div>
          {afterCrash && <p role="alert" className="text-sm text-bad">{step === 'other' ? 'This frame is at or after the crash. Pick an earlier one.' : 'This frame is at or after the crash. Pick an earlier one where the lane is clear.'}</p>}
        </div>

        <aside className="text-sm lg:sticky lg:top-[100px] lg:flex lg:max-h-[calc(100vh-160px)] lg:flex-col" aria-label="Calibration settings">
          <div className="space-y-5 lg:min-h-0 lg:flex-1 lg:overflow-y-auto lg:pr-2">
            <h1 className="font-serif text-[44px] font-normal leading-[1.05] tracking-[-0.02em] text-ink">
              {step === 'lane' ? 'Mark your lane' : pick ? 'Is this the other car?' : 'Pick the other car'}
            </h1>
            <p role="status" aria-live="polite" data-testid="calibration-instruction" className="text-[15px] text-ink2">{instruction}</p>
            {step === 'lane' && <>
              <fieldset className="space-y-1 text-[15px]">
                <legend className="mb-2 font-medium text-ink">The lines are</legend>
                <label className="flex min-h-[44px] items-center gap-3"><input type="radio" name="mode" checked={mode === 'dashes'} onChange={() => setMode('dashes')} className="accent-accent" />
                  Dashed, on at least one side</label>
                <label className="flex min-h-[44px] items-center gap-3"><input type="radio" name="mode" checked={mode === 'width_only'} onChange={() => setMode('width_only')} className="accent-accent" />
                  Solid, or a curb</label>
              </fieldset>
              {check && check.problems.length > 0 && (
                <ul aria-label="Shape problems" className="space-y-1 text-[15px] text-accent-text">{check.problems.map((t) => <li key={t}>{t}</li>)}</ul>
              )}
            <Section title="More" open={false}>
            <Section title="Lane lines">
              <details className="text-ink2">
                <summary className="cursor-pointer text-ink2">How to place the corners</summary>
                <div className="mt-2 flex gap-3">
                  <svg viewBox="0 0 120 90" className="h-20 w-24 shrink-0 border border-line bg-panel" aria-hidden="true">
                    <path d="M18 88 L52 8" stroke="#3b3832" strokeWidth="2" />
                    <path d="M102 88 L68 8" stroke="#3b3832" strokeWidth="2" strokeDasharray="9 7" />
                    <path d="M27 66 L93 66 L80 34 L41 34 Z" fill="rgba(163,90,12,0.18)" stroke="#a35a0c" strokeWidth="1.2" />
                    {[[27, 66, '1'], [93, 66, '2'], [80, 34, '3'], [41, 34, '4']].map(([x, y, t]) => (
                      <g key={t as string}><circle cx={x as number} cy={y as number} r="5" fill="#a35a0c" />
                        <text x={x as number} y={(y as number) + 3} textAnchor="middle" fontSize="7" fill="#f6f3ec">{t}</text></g>
                    ))}
                  </svg>
                  <ol className="list-decimal space-y-1 pl-4 text-xs">
                    <li>Pick a frame <strong>before the crash</strong> where your lane's two lines are clearly visible.</li>
                    <li>Drag <strong>1</strong> and <strong>2</strong> onto the left and right lines of your lane, as close to you as
                      the road is visible (just above your hood, never on it).</li>
                    <li>Drag <strong>3</strong> and <strong>4</strong> onto the same two lines further ahead. With dashed lines, put
                      1/2 at the start of a dash and 3/4 at the start of the next dash.</li>
                    <li>Then tap the other car's box on any frame.</li>
                  </ol>
                </div>
              </details>
              <details className="text-ink2" open={false}>
              <summary className="cursor-pointer text-ink2">Corner details</summary>
              <ul aria-label="Calibration corners" className="mt-2 space-y-2">
                {CORNERS.map((name, k) => {
                  const st = status(k)
                  const c = check?.corners[k]
                  return (
                    <li key={name} aria-label={`Corner ${k + 1} (${name})`} className="flex items-start gap-2">
                      <span aria-hidden="true" className={`mt-1 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border-2 bg-accent text-xs font-semibold text-page ${MARK[st].ring}`}>{k + 1}</span>
                      <div className="min-w-0 flex-1">
                        <span className="text-ink2">{name}: </span>
                        <span className={MARK[st].text}>
                          {st === 'snapped' ? 'On the paint' : st === 'kept' ? 'Kept your click (not on detected paint)'
                            : st === 'missed' ? `Not on the paint: ${c?.reason ?? 'no paint found'}.` : 'Checking…'}
                        </span>
                        {onHood(k) && <span className="block text-bad">This corner is on your hood. Move it up onto the road.</span>}
                        {st === 'missed' && (
                          <button type="button" onClick={() => setKept((ks) => ks.map((x, i) => (i === k ? true : x)))}
                                  aria-label={`Keep my click for corner ${k + 1}`}
                                  className="mt-1 block rounded border border-accent px-2 py-1 text-xs text-accent-text hover:bg-accent/30">
                            Keep my click
                          </button>
                        )}
                        {st === 'kept' && (
                          <button type="button" onClick={() => setKept((ks) => ks.map((x, i) => (i === k ? false : x)))}
                                  className="mt-1 block text-xs text-ink2 underline underline-offset-2">Undo</button>
                        )}
                      </div>
                    </li>
                  )
                })}
              </ul>
              {anyOff && (
                <p className="text-xs text-ink2">
                  A kept click isn't refined onto the paint, so it counts half as much as a corner on the paint toward the two
                  needed for full accuracy; with fewer, the result is marked lower confidence.
                </p>
              )}
              </details>
            </Section>

            <Section title="Road setup" open={false}>
              <fieldset className="space-y-1">
                <legend className="text-ink2">The left line of your lane (corners 1 and 4) is</legend>
                <label className="flex items-center gap-2"><input type="radio" name="left_line" checked={leftLine === 'centre'} onChange={() => setLeftLine('centre')} />
                  the center line: traffic beyond it comes the other way</label>
                <label className="flex items-center gap-2"><input type="radio" name="left_line" checked={leftLine === 'lane'} onChange={() => setLeftLine('lane')} />
                  a lane line: traffic beyond it goes my way</label>
                <label className="flex items-center gap-2"><input type="radio" name="left_line" checked={leftLine === 'unknown'} onChange={() => setLeftLine('unknown')} />
                  not sure</label>
                <span className="block text-xs text-ink3">Needed to tell whether a vehicle crossed into oncoming traffic.</span>
              </fieldset>
              {lanes !== null && (
                <LanesField value={lanes} suggestion={check?.lanes ?? null} onChange={(n) => { setLanes(n); setLanesPicked(true) }} />
              )}
              <label className="block space-y-1">
                <span className="text-ink2">Lane width (between the two lines)</span>
                <select value={WIDTHS.some((w) => w.m === width) ? width : ''} onChange={(e) => e.target.value && setWidth(Number(e.target.value))}
                        aria-label="Lane width" className="w-full rounded border border-line2 bg-panel px-2 py-2">
                  {WIDTHS.map((w) => <option key={w.m} value={w.m}>{w.label}</option>)}
                  <option value="">Other (type it below)</option>
                </select>
                <input type="number" step="0.05" min={2} max={5} value={width} onChange={(e) => setWidth(Number(e.target.value))}
                       aria-label="Lane width in meters" className="w-28 rounded border border-line2 bg-panel px-2 py-1" /> m
              </label>
              {mode === 'dashes' ? (
                <label className="block space-y-1">
                  <span className="text-ink2">Distance from 1/2 to 3/4 along the lane</span>
                  <select value={LENGTHS.some((l) => l.m === length) ? length : ''} onChange={(e) => e.target.value && setLength(Number(e.target.value))}
                          aria-label="Rectangle length" className="w-full rounded border border-line2 bg-panel px-2 py-2">
                    {LENGTHS.map((l) => <option key={l.m} value={l.m}>{l.label}</option>)}
                    <option value="">Other (type it below)</option>
                  </select>
                  <input type="number" step="0.1" min={1} max={60} value={length} onChange={(e) => setLength(Number(e.target.value))}
                         aria-label="Rectangle length in meters" className="w-28 rounded border border-line2 bg-panel px-2 py-1" /> m
                </label>
              ) : (
                <label className="block space-y-1">
                  <span className="text-ink2">Lens angle (check the camera's box or manual)</span>
                  <select value={hfov ?? ''} onChange={(e) => setHfov(e.target.value === '' ? null : Number(e.target.value))} aria-label="Lens angle"
                          className="w-full rounded border border-line2 bg-panel px-2 py-2">
                    <option value="">Not sure: use the usual lens for the camera type you chose</option>
                    {LENSES.map((l) => <option key={l} value={l}>{l}° wide</option>)}
                  </select>
                  <span className="block text-xs text-ink3">Without dashes, distances along the road rest on this. Positions across the road don't.</span>
                </label>
              )}
              <label className="flex items-start gap-2">
                <input type="checkbox" checked={scaleFromOverlay} onChange={(e) => setScaleFromOverlay(e.target.checked)} className="mt-1" />
                <span>
                  <span className="text-ink2">Scale distances from the video's own speed display</span>
                  <span className="block text-xs text-ink3">Only if the dashcam shows its speed on screen. Distances are then
                    calibrated from it (labelled in the report), and that speed is no longer an independent check.</span>
                </span>
              </label>
            </Section>
            {onAdjustImpact && <button type="button" onClick={onAdjustImpact} className="min-h-[44px] text-[14px] text-ink2 underline underline-offset-4">Change the moment they hit</button>}
            </Section>
            </>}
            {step === 'other' && pick && autoPicked && (
              <div className="flex gap-3">
                <button type="button" onClick={() => { setAutoPicked(false); setFrame(pick.frame) }}
                        className="min-h-[44px] rounded bg-ink px-5 text-[15px] font-medium text-page hover:bg-white">Yes</button>
                <button type="button" onClick={() => { setPick(null); setAutoPicked(false) }}
                        className="min-h-[44px] rounded border border-line3 px-5 text-[15px] text-ink hover:border-ink2">Pick another</button>
              </div>
            )}
            {step === 'other' && pick && !autoPicked && otherType && (
              <OtherTypePicker types={types} suggestion={suggestion} value={otherType.type} source={otherType.source}
                               onChange={(type, source) => setOtherType({ type, source, track: suggestion?.track })} />
            )}
            {step === 'other' && <Section title="Other car (B)" open={!pick}>
              <p className="text-ink2" aria-live="polite">
                {pick
                  ? autoPicked
                    ? 'The only car coming toward yours, boxed on this frame.'
                    : `Tapped on frame ${pick.frame}.`
                  : cands?.tap_required
                    ? (cands.plausible.length
                      ? `Tap the other car. ${cands.plausible.length} could be it (dashed boxes, best first).`
                      : 'Tap the other car. None is clearly coming toward yours before the crash.')
                    : 'Tap the other car on any frame.'}
              </p>
              {cands && cands.candidates.some((c) => c.plausible) && (
                <ul className="space-y-1">
                  {cands.candidates.filter((c) => c.plausible).slice(0, 4).map((c, k) => (
                    <li key={c.track}>
                      <button type="button" onClick={() => setFrame(c.last_frame)} className="text-accent-text underline underline-offset-2">
                        Show guess {k + 1} ({c.cls}{c.time_to_contact_s != null ? `, contact in about ${c.time_to_contact_s.toFixed(1)} s` : ''})
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              {pick && !autoPicked && (
                <button type="button" onClick={() => { setPick(null); setAutoPicked(false) }} className="block min-h-[44px] underline underline-offset-4">Pick another</button>
              )}
            </Section>}
          </div>
          <div className="space-y-2 pt-5">
            {submitError && <p role="alert" className="text-bad">{submitError}</p>}
            {step === 'lane' ? (
              <button type="button" onClick={() => { setStep('other'); const first = cands?.candidates.find((c) => c.plausible); const best = pick ?? (first ? clearestView(dets.frames, first.track, impactIdx - 3) ?? { frame: first.last_frame } : null); if (best) setFrame(best.frame) }} disabled={afterCrash}
                      className="min-h-[44px] rounded bg-ink px-5 text-[15px] font-medium text-page hover:bg-white disabled:bg-line2 disabled:text-ink3">
                Next, the other car
              </button>
            ) : (<>
              <button type="button" onClick={() => void submit()} disabled={busy || autoPicked || (!pick && cands?.tap_required === true)}
                      className="min-h-[44px] rounded bg-ink px-5 text-[15px] font-medium text-page hover:bg-white disabled:bg-line2 disabled:text-ink3">
                {busy ? 'Starting…' : 'Work it out'}
              </button>
              <button type="button" onClick={() => setStep('lane')} className="block min-h-[44px] text-[14px] text-ink2 underline underline-offset-4">Back to the lane</button>
            </>)}
          </div>
        </aside>
      </div>
    </section>
  )
}
