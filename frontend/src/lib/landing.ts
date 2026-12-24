/** The public landing page's numbers (components/site/Website.tsx draws them): all from the real data files. */
import { asset, home } from './asset'
import { REPO_URL } from '../components/SiteFooter'

/** frontend/public/landing/data.json (backend/scripts/landing_data.py): real paths, boxes, frames and trial counts */
export interface LandingData {
  times: number[]; frames: string[]
  paths: { t: number; a: [number, number]; b: [number, number]; b_deg: number; a_mph: number; b_mph: number; b_kind: string }[]
  /** where the cars really were (the clip's truth.json, same times and mapping): the hero draws these, so the drawing
   * matches the video; speeds, gap and verdict stay as measured */
  true_paths: { t: number; a: [number, number]; b: [number, number]; b_deg: number }[]
  boxes: ([number, number, number, number] | null)[]
  trials: { rows: { name: string; right: number; none: number; wrong: number }[]; totals: { right: number; none: number; wrong: number } }
  camera: { height_m: number; hfov_deg: number; pitch_down_deg: number }
}
/** frontend/public/landing/hero/gap-sweep.json (backend/scripts/hero_gap_sweep.py): the engine's verdict at each gap */
export interface Sweep {
  measured_gap_s: number; measured_distance_m: number; fact_t: number; rule_threshold_s: number; margin_sigma: number; gap_sigma_s: number
  steps: { gap_s: number; measured: boolean; split_range: { A: [number, number]; B: [number, number] } | null; left_turn_rule: string }[]
}
/** frontend/public/landing/hero/gap-stills.json (backend/scripts/hero_gap_stills.py): the dashcam picture at each gap:
 * the real frame at the measured gap, a Blender still with A moved along its lane everywhere else; B's box in % */
export interface Stills {
  a_speed_m_s: number
  steps: { gap_s: number; frame: string; simulated: boolean; box: [number, number, number, number] | null }[]
}
type Change = { target: { value: string } }
interface Actions {
  replay: () => void; move: (e: Change) => void; moveRuler: (e: Change) => void
  hoverRuler: (e: React.MouseEvent<HTMLElement>) => void; scrub: (e: Change) => void
}
export interface LandingState { gap: number; t: number | null; hit: number; ruler: number; clip: number }

const PX_PER_M = 9.52 // the hero drawing's scale (landing_data.py)
export const FT = 3.2808
const LANE_HALF_M = 1.83 // half a 12 ft (3.66 m) lane
const f1 = (x: number) => x.toFixed(1)
/** a speed in two digit widths (a figure space before one digit), so A and B sit evenly under the time */
const pad2 = (mph: number) => String(Math.round(mph)).padStart(2, '\u2007')
const pct = (x: number) => Math.round(x * 100)

/** The render camera (1.32 m up, 110 degree lens, 1.5 degrees down) on a 960 x 540 frame: rows to distances and back. */
export function laneRuler(cam: LandingData['camera']) {
  const FOC = 480 / Math.tan((cam.hfov_deg / 2) * Math.PI / 180), PIT = cam.pitch_down_deg * Math.PI / 180, CH = cam.height_m
  const rowAt = (m: number) => 270 + FOC * Math.tan(Math.atan(CH / m) - PIT)
  const distAt = (y: number) => CH / Math.tan(Math.atan((y - 270) / FOC) + PIT)
  const halfAt = (m: number) => FOC * LANE_HALF_M / (m * Math.cos(PIT) + CH * Math.sin(PIT))
  /** feet off on the road for one pixel off in the image, at `ft` feet out */
  const pixelCostFt = (ft: number) => { const y = rowAt(ft / FT); return Math.abs(distAt(y - 0.5) - distAt(y + 0.5)) * FT }
  return { rowAt, distAt, halfAt, pixelCostFt }
}

/** The values the page draws at a moment: everything computed from the data, nothing typed in. */
export function landingValues(d: LandingData, sweep: Sweep, s: LandingState, actions: Actions, samplesOnSite: number,
                              stills: Stills | null = null, local = false) {
  const P = d.paths
  const Q = d.true_paths
  const at = (t: number) => {
    const f = Math.max(0, Math.min(P.length - 1.001, (t - d.times[0]) * 10)), i = Math.floor(f), k = f - i
    const a = P[i], q = Q[i], r = Q[i + 1]
    return { ax: q.a[0] + (r.a[0] - q.a[0]) * k, ay: q.a[1] + (r.a[1] - q.a[1]) * k, bx: q.b[0] + (r.b[0] - q.b[0]) * k,
             by: q.b[1] + (r.b[1] - q.b[1]) * k, bdeg: q.b_deg + (r.b_deg - q.b_deg) * k, amph: a.a_mph, bmph: a.b_mph }
  }
  const boxOf = (b: readonly number[] | null | undefined) =>
    b ? { x: b[0], y: b[1], w: +(b[2] - b[0]).toFixed(1), h: +(b[3] - b[1]).toFixed(1), b: b[3], o: 1 } : { x: 47, y: 47, w: 2, h: 2, b: 50, o: 0 }
  const box = (i: number) => boxOf(d.boxes[Math.max(0, Math.min(d.boxes.length - 1, i))])
  // the engine's verdict at the nearest swept gap
  const step = sweep.steps.reduce((m, x) => (Math.abs(x.gap_s - s.gap) < Math.abs(m.gap_s - s.gap) ? x : m))
  const applies = step.left_turn_rule === 'applies'
  const lastOn = [...sweep.steps].reverse().find((x) => x.left_turn_rule === 'applies')?.gap_s ?? 0
  const live = s.t !== null
  const now = at(live ? s.t! : sweep.fact_t)
  const closing = sweep.measured_distance_m / sweep.measured_gap_s // m/s
  const pxPerS = closing * PX_PER_M
  const factA = at(sweep.fact_t)
  const conflictX = factA.ax + 21.5 + sweep.measured_gap_s * pxPerS // where A's front would be at a gap of 0
  const front = conflictX - s.gap * pxPerS
  const ax = live ? now.ax : front - 21.5
  const last = d.frames.length - 1
  const hi = live ? Math.max(0, Math.min(last, Math.round((s.t! - d.times[0]) * 10))) : Math.round((sweep.fact_t - d.times[0]) * 10)
  const R = laneRuler(d.camera)
  const m = s.ruler / FT, y = R.rowAt(m), half = R.halfAt(m)
  const cost = R.pixelCostFt(s.ruler)
  const near = 6 / FT, far = 100 / FT
  const lanePoly = `M${f1(480 - R.halfAt(near))} ${f1(R.rowAt(near))}L${f1(480 - R.halfAt(far))} ${f1(R.rowAt(far))}L${f1(480 + R.halfAt(far))} ${f1(R.rowAt(far))}L${f1(480 + R.halfAt(near))} ${f1(R.rowAt(near))}Z`
  const laneTicks = [10, 20, 30, 40, 50, 60, 70, 80, 90].map((ft) => { const mm = ft / FT; return `M${f1(480 - R.halfAt(mm))} ${f1(R.rowAt(mm))}H${f1(480 + R.halfAt(mm))}` }).join('')
  // Frame by frame: the clip, the box, both speeds; B dotted while its position is assumed
  const ci = Math.max(0, Math.min(last, Math.round((s.clip - d.times[0]) * 10)))
  const c = P[ci], seen = c.b_kind === 'measured' || c.b_kind === 'interpolated'
  const span = d.times[last] - d.times[0] - 0.2 // the chart runs 1.0 to 4.8 s
  const cx = (t: number) => ((t - d.times[0]) / span) * 380
  const cy = (mph: number) => 300 - mph * 6
  const chart = P.filter((p) => p.t <= d.times[0] + span + 1e-6)
  const firstSeen = chart.findIndex((p) => p.b_kind === 'measured' || p.b_kind === 'interpolated')
  const line = (pts: typeof chart, key: 'a_mph' | 'b_mph') => pts.map((p, i) => `${i ? 'L' : 'M'}${f1(cx(p.t))} ${f1(cy(p[key]))}`).join('')
  const bSeen = firstSeen < 0 ? [] : chart.slice(firstSeen)
  const aMph = chart.map((p) => p.a_mph), bMph = bSeen.map((p) => p.b_mph)
  const ticks = (n: number, col: string) => ({ flex: `${n} 1 0`, background: `linear-gradient(90deg, ${col} 55%, transparent 55%) 0 0 / calc(100% / ${Math.max(1, n)}) 100%` })
  const verdict = applies ? 'B had to yield' : 'No verdict'
  // the dashcam picture while dragging: the still for the nearest swept gap (the real frame at the measured gap)
  const still = stills ? stills.steps.reduce((m, x) => (Math.abs(x.gap_s - s.gap) < Math.abs(m.gap_s - s.gap) ? x : m)) : null
  const mph = Math.round(closing * 2.236936)
  const feetRight = Math.min(front - 12, 788) // the label ends left of the measuring line and of the buildings (x 800+)
  return {
    gap: s.gap, replay: actions.replay, replayLabel: live ? 'Playing' : 'Replay',
    heroFrame: asset(`/${!live && still ? still.frame : d.frames[hi]}`),
    hb: live ? box(hi) : still ? boxOf(still.box) : step.measured ? box(hi) : boxOf(null),
    truthNote: 'Cars are drawn where they really were. The numbers are what CrashLens measured.',
    heroAlt: !live && still?.simulated ? `Simulated: what driver A’s dashcam would see with a ${s.gap.toFixed(2)} s gap` : 'What driver A’s dashcam sees',
    viewLabel: live ? `Dashcam, ${f1(s.t!)} s` : step.measured ? 'Dashcam, just before B turns'
      : still ? `Simulated, ${s.gap.toFixed(2)} s gap` : `The real gap was ${sweep.measured_gap_s.toFixed(2)} s`,
    aT: `translate(${f1(ax)} ${f1(live ? now.ay : factA.ay)})`,
    bT: `translate(${f1(now.bx)} ${f1(now.by)}) rotate(${f1(now.bdeg)})`,
    aTrail: live ? `M${f1(Q[0].a[0])} ${f1(Q[0].a[1])}H${f1(Math.max(Q[0].a[0], ax - 22))}` : 'M0 0',
    dimO: live ? 0 : 1, dimX: front, bTrail: 'M' + Q.map((x) => `${x.b[0]} ${x.b[1]}`).join('L'), feetX: feetRight, mph, dimPath: `M${f1(front)} 138V150M${f1(conflictX)} 138V150M${f1(front)} 144H${f1(conflictX)}`,
    feet: Math.round(s.gap * closing * FT),
    hitO: live && s.hit > 0 ? Math.max(0, 1 - s.hit / 1.1) : 0, hitR: 12 + s.hit * 46,
    tone: live ? '#E8EBE5' : applies ? '#F0766A' : '#E8EBE5',
    readLabel: live ? `${f1(s.t!)} s` : 'Gap when B turned',
    readValue: live ? `A ${Math.round(now.amph)}  B ${Math.round(now.bmph)} mph` : `${s.gap.toFixed(2)} s`,
    live, readA: `A ${pad2(now.amph)} mph`, readB: `B ${pad2(now.bmph)} mph`, local,
    homeHref: local ? home() : '#top', analyzeHref: local ? home() : '#run',
    verdict: live ? (s.t! >= d.times[last] ? 'Impact' : ' ') : verdict,
    detail: live ? ' ' : applies && step.split_range ? `${pct(step.split_range.B[0])}–${pct(step.split_range.B[1])}% at fault, § 545.152` : `The left-turn rule stops at ${lastOn.toFixed(1)} s`,
    spoken: `${s.gap.toFixed(2)} seconds. ${verdict}`,
    move: actions.move,
    rulerFt: s.ruler, rulerFrame: asset(`/${d.frames[Math.round((3.7 - d.times[0]) * 10)]}`),
    pxCost: cost < 1 ? `${Math.max(1, Math.round(cost * 12))} ${Math.round(cost * 12) <= 1 ? 'inch' : 'inches'}` : `${f1(cost)} ft`,
    bar: `M${f1(480 - half)} ${f1(y)}H${f1(480 + half)}`, lanePoly, laneTicks,
    moveRuler: actions.moveRuler, hoverRuler: actions.hoverRuler,
    clipT: s.clip, clipFrame: asset(`/${d.frames[ci]}`), cb: box(ci), clipA: c.a_mph, clipB: c.b_mph,
    clipBText: seen ? `B ${c.b_mph} mph` : 'B not found yet', clipClock: f1(s.clip),
    clipSpoken: `${f1(s.clip)} seconds. A ${c.a_mph} miles per hour. ${seen ? `B ${c.b_mph} miles per hour` : 'B not found yet'}`,
    px: f1(cx(s.clip)), pa: f1(cy(c.a_mph)), pb: f1(cy(c.b_mph)), playhead: `M${f1(cx(s.clip))} 30V300`, scrub: actions.scrub,
    aPath: line(chart, 'a_mph'), bAssumedPath: line(chart.slice(0, firstSeen < 0 ? chart.length : firstSeen + 1), 'b_mph'), bPath: line(bSeen, 'b_mph'),
    speedLabel: `Speed of both cars over the clip. A stays between ${Math.min(...aMph)} and ${Math.max(...aMph)} mph. B goes from ${bMph[0] ?? '?'} to ${bMph[bMph.length - 1] ?? '?'} mph as it turns.`,
    samplesLink: `${samplesOnSite} ${samplesOnSite === 1 ? 'sample' : 'samples'}`, samplesHref: '?page=samples',
    resultsHref: `${REPO_URL}/blob/main/docs/results.md`, creditsHref: '?page=credits', licenseHref: `${REPO_URL}/blob/main/LICENSE`,
    trials: d.trials.rows.map((r) => ({ n: r.name, k: r.right, c: r.right ? '#E8EBE5' : '#8B948C',
      s1: ticks(r.right, '#E8EBE5'), s2: ticks(r.none, '#3A413B'), s3: ticks(r.wrong, '#F0766A') })),
  }
}

