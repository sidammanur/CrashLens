/**
 * Plain-language wording for everything the app shows about a case: measured facts, why a rule did or didn't
 * apply, reconstruction quality and errors. The raw values (fact IDs, field names, engine reasons) appear only in
 * the collapsed Technical details section.
 */
import type { Fact, ReconReport } from '../types'
import { mph } from './format'

const D = (a: unknown) => `driver ${String(a)}`
const Cap = (s: string) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s)
const num = (v: unknown, digits = 1) => (typeof v === 'number' ? String(Number(v.toFixed(digits))) : String(v))
const round = (v: unknown) => (typeof v === 'number' ? String(Math.round(v)) : String(v))
const words = (s: string) => s.replace(/_/g, ' ')
/** Meters as whole feet: the site shows distances in feet. */
const ft = (m: unknown) => (typeof m === 'number' ? `${Math.round(m * 3.28084)} ft` : String(m))
/** A measured difference counts only if it holds at twice its own error, the same margin the rules engine uses. */
const MARGIN_SIGMA = 2

/** A fact whose value was worked out from another fact, not seen in the video (driver B's light from A's). */
export const isInferred = (f: Pick<Fact, 'evidence'>) => f.evidence?.inferred === true
/** Which driver's light an inferred light was worked out from ("A"), if the method says. */
export const inferredFrom = (f: Pick<Fact, 'evidence'>): string | null =>
  String(f.evidence?.method ?? '').match(/inferred from ([AB])'s light/)?.[1] ?? null
/** The line under an inferred fact, in place of the video window it doesn't have. */
export const inferredNote = (f: Pick<Fact, 'evidence'>) => {
  const src = inferredFrom(f)
  return `Inferred${src ? ` from ${D(src)}'s light` : ''}, not seen in the video.`
}

/** What each kind of fact is about, as a phrase ("speed over the limit"). */
export const FACT_LABEL: Record<string, string> = {
  speed_over_limit: 'speed over the limit',
  turning_left: 'a left turn',
  oncoming_ttc_s: 'how far away the oncoming vehicle was',
  signal_state_at_entry: 'the light on entry',
  could_avoid: 'whether they could have stopped in time',
  impact: 'the kind of impact',
  following_time_gap: 'the following distance',
  lane_change: 'a lane change',
  left_of_center: 'crossing the center line',
  stopped_at_stop_sign: 'stopping at the stop sign',
  braking_onset: 'when braking started',
  finding: 'a finding in outside evidence',
  contact_point: 'where the damage is',
  traffic_control: 'the traffic control',
  posted_limit: 'the posted limit',
  road_condition: 'the road surface',
}

/** Rule titles by id (the same as backend/crashlens/fault/rules.yaml; backend/tests/test_ui_copy.py keeps them in step). */
export const RULE_TITLE: Record<string, string> = {
  red_light: 'Ran a red light',
  stop_sign: 'Failed to stop at a stop sign',
  left_turn_yield: 'Failed to yield on a left turn',
  follow_too_close: 'Followed too closely',
  left_of_center: 'Drove left of the center line',
  unsafe_lane_change: 'Unsafe lane change',
  unsafe_speed: 'Unsafe speed',
  failed_to_avoid: 'Failed to avoid the collision',
}

/** Words for a raw value: booleans as yes/no, snake_case as spaced words. */
export function plainValue(v: unknown): string {
  if (v === true || v === 'True' || v === 'true') return 'yes'
  if (v === false || v === 'False' || v === 'false') return 'no'
  if (typeof v === 'number') return num(v, 2)
  if (typeof v === 'string' && /^-?\d+(\.\d+)?$/.test(v)) return num(Number(v), 2)
  if (v !== null && typeof v === 'object')
    return Object.entries(v as Record<string, unknown>).map(([k, x]) => `${words(k)} ${plainValue(x)}`).join(', ')
  return words(String(v))
}

/** Any backend text: known fact types become their phrase, any other snake_case token becomes spaced words. */
export function plainText(s: string): string {
  return s
    .replace(/\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b/g, (t) => FACT_LABEL[t] ?? words(t))
    .replace(/\bprimary violation\b/g, 'main violation')
}

const IMPACT: Record<string, string> = { angle: 'side (angle)', head_on: 'head-on', rear_end: 'rear-end', sideswipe: 'sideswipe' }

/** One sentence for a fact, with its key numbers. */
export function factSentence(f: Fact): string {
  const v = f.value
  const a = D(f.actor)
  switch (f.type) {
    case 'speed_over_limit': {
      const over = typeof v.over_mph === 'number' ? v.over_mph : null
      const sigma = typeof v.over_mph_sigma === 'number' ? v.over_mph_sigma : null
      const base = `${Cap(a)} was going ${round(v.speed_mph)} mph where the limit is ${round(v.limit_mph)} mph`
      if (over !== null && sigma !== null && Math.abs(over) < MARGIN_SIGMA * sigma)
        return `${base}. Too close to call: the difference is smaller than the speed measurement's own error.`
      return `${base} (${round(over)} mph over).`
    }
    case 'turning_left':
      return `${Cap(a)} turned left across the oncoming lane (a ${round(v.heading_change_deg)}° turn).`
    case 'oncoming_ttc_s':
      return `When ${a} turned, ${D(v.other)} was ${num(v.ttc_s)} s${v.distance_m != null ? ` (${ft(v.distance_m)})` : ''} away.`
    case 'signal_state_at_entry':
      if (isInferred(f))
        return `${Cap(a)}'s light was probably ${plainValue(v.signal_state)} when ${a} entered the intersection (inferred${inferredFrom(f) ? ` from ${D(inferredFrom(f)!)}'s light` : ''}, not seen).`
      return v.crossed_stop_line === false
        ? `${Cap(a)}'s light was ${plainValue(v.signal_state)} as ${a} approached (${a} hadn't reached the stop line).`
        : `${Cap(a)}'s light was ${plainValue(v.signal_state)} when ${a} entered the intersection.`
    case 'could_avoid':
      return `${Cap(a)} ${v.could_avoid ? 'could' : "couldn't"} have stopped in time: stopping${v.speed_mph != null ? ` from ${round(v.speed_mph)} mph` : ''} takes about ${ft(v.stop_distance_m)}, and the gap was ${ft(v.gap_m)}.`
    case 'impact': {
      const parts = Object.entries((v.contact ?? {}) as Record<string, string>)
      const how = parts.length === 2 ? `: ${D(parts[0][0])}'s ${words(parts[0][1])} hit ${D(parts[1][0])}'s ${words(parts[1][1])}` : ''
      const close = typeof v.closing_speed_ms === 'number' ? `, closing at ${mph(v.closing_speed_ms)} mph` : ''
      return `The crash was a ${IMPACT[String(v.impact_type)] ?? plainValue(v.impact_type)} impact${how}${close}.`
    }
    case 'following_time_gap':
      return `${Cap(a)} was following ${num(v.gap_s)} s (${ft(v.gap_m)}) behind the vehicle ahead.`
    case 'lane_change':
      return `${Cap(a)} changed lanes to the ${plainValue(v.direction)}, with a ${num(v.gap_s)} s gap to the vehicle in that lane.`
    case 'left_of_center':
      return v.over_at_impact
        ? `${Cap(a)} was ${ft(v.over_at_impact_m)} over the center line at the impact.`
        : `${Cap(a)} went up to ${ft(v.max_over_m)} over the center line before the impact.`
    case 'stopped_at_stop_sign':
      return v.stopped ? `${Cap(a)} stopped at the stop sign.` : `${Cap(a)} didn't stop at the stop sign (slowest ${round(v.min_speed_mph)} mph).`
    case 'braking_onset':
      return `${Cap(a)} started braking ${num(v.t_before_impact_s)} s before the impact, at ${round(v.speed_mph)} mph.`
    case 'finding':
      return `${Cap(plainText(String(v.detail ?? 'a finding in outside evidence')))}.`.replace(/\.\.$/, '.')
    case 'contact_point':
      return `A photo shows damage on ${a}'s ${plainValue(v.zone)}.`
    case 'traffic_control':
      return `A photo shows a ${plainValue(v.control)} for ${a}.`
    case 'posted_limit':
      return `A photo shows a ${num(v.limit_mph)} mph limit for ${a}.`
    case 'road_condition':
      return `The road was ${plainValue(v.condition)}${v.as_reported ? ` (${plainText(String(v.as_reported))})` : ''}.`
    default: {
      const label = FACT_LABEL[f.type] ?? words(f.type)
      const vals = Object.entries(v).map(([k, x]) => `${words(k)} ${plainValue(x)}`).join(', ')
      return `${Cap(label)} for ${a}${vals ? `: ${vals}` : ''}.`
    }
  }
}

const OP: Record<string, string> = { eq: '', ne: 'anything but ', gt: 'more than ', ge: 'at least ', lt: 'less than ', le: 'at most ', in: 'one of ' }

/** Subject of a "needs" reason per fact, and how it joins its value. */
function subject(fact: string, field: string, actor: string): [string, string] {
  if (fact === 'signal_state_at_entry') return [`${Cap(D(actor))}'s light on entry`, ' was ']
  if (fact === 'could_avoid') return [`Whether ${D(actor)} could have stopped in time`, ': ']
  if (fact === 'impact') return ['The kind of impact', ' was ']
  return [`${Cap(FACT_LABEL[fact] ?? words(fact))} for ${D(actor)} (${words(field)})`, ' was ']
}

/** One line of "why a rule did or didn't apply", from the rules engine's reason. */
export function diagnosticReason(r: string): string {
  let m = r.match(/^missing: (\w+) for ([AB]) was not extracted; it is produced (.*)$/)
  if (m) {
    const why = m[3].replace(/\s*\([^)]*\)\s*$/, '').trim()
    return `${Cap(FACT_LABEL[m[1]] ?? words(m[1]))} wasn't measured for ${D(m[2])}: it is worked out ${plainText(why)}.`
  }
  m = r.match(/^false: (\w+)\.(\w+) = (.+?) for ([AB]) \(needs (\w+) (.+?)\)/)
  if (m) {
    const [subj, join] = subject(m[1], m[2], m[4])
    return `${subj}${join}${plainValue(m[3])}; this rule needs ${OP[m[5]] ?? ''}${plainValue(m[6])}.`
  }
  m = r.match(/^held: (\w+)\.(\w*) = (.+?) \((\w+) (.+?)\)/)
  if (m && (!m[2] || m[4] === 'exists')) return `${Cap(FACT_LABEL[m[1]] ?? words(m[1]))} was measured.`
  if (m) return `${Cap(FACT_LABEL[m[1]] ?? words(m[1]))}: ${plainValue(m[3])} (needed ${OP[m[4]] ?? ''}${plainValue(m[5])}).`
  if (r.startsWith('none of the alternatives held')) return 'None of these held:'
  m = r.match(/^optional (\w+) for ([AB]): not extracted/)
  if (m) return `${Cap(FACT_LABEL[m[1]] ?? words(m[1]))} wasn't measured for ${D(m[2])} (it isn't required).`
  return Cap(plainText(r))
}

/** Why a verdict is labelled low confidence, in plain words. */
export function confidenceReason(r: string): string {
  const m = r.match(/^(\w+) for ([AB]): \w+ = [-\d.]+ with sigma [\d.]+; at [+-]\d sigma no primary rule holds/)
  if (m)
    return `The measurement of ${FACT_LABEL[m[1]] ?? words(m[1])} for ${D(m[2])} is within its own margin of error of the point where the rule would stop applying.`
  const w = r.match(/^the evidence for a primary violation is weak \(([\d.]+); a confident split needs ([\d.]+)\)/)
  if (w) return `The evidence for a main violation is weak (${w[1]}, where ${w[2]} is needed for a confident split).`
  const i = r.match(/^the only violation charged to ([AB]) rests on a light state inferred from ([AB])'s light/)
  if (i)
    // The engine's reason goes on about oncoming traffic and protected left arrows; that holds only when the other
    // driver is oncoming, and in the red-light sample B is cross traffic. Say only what is true in every case.
    return `${Cap(D(i[1]))}'s light wasn't seen in the video. It was worked out from ${D(i[2])}'s light, and the only violation charged to ${D(i[1])} rests on it.`
  return Cap(plainText(r))
}

/** The reconstruction-quality lines: [label, value]. */
export function reconLines(r: ReconReport, fps = 10): [string, string][] {
  const lens = r.focal_source === 'homography' ? 'lens angle measured from the road' : 'lens angle assumed (110°)'
  const height = r.camera_height_m !== null ? `${r.camera_height_m.toFixed(2)} m above the road` : 'height unknown'
  const own = r.ego_frames_total > 0 ? `${Math.round((100 * r.ego_frames_ok) / r.ego_frames_total)}% of the clip` : 'not measured'
  const light =
    r.signal_source === 'detected'
      ? 'Colour read from the video' + (r.signals_inferred.length > 0 ? "; the other driver's light is worked out from the signal timing" : '')
      : 'Signal not visible'
  return [
    ['Camera setup', `${height} · ${lens}`],
    ["How well your car's motion was measured", own],
    ['Other vehicle', `${r.other_cls}, tracked for ${(r.other_frames / fps).toFixed(1)} s`],
    ['Traffic light', light],
  ]
}

/** An error for the screen: no status codes or request paths, and a next step when the server is unreachable. */
export function plainError(e: unknown): string {
  const raw = e instanceof Error ? e.message : String(e)
  if (/failed to fetch|networkerror|load failed/i.test(raw))
    return "The app can't reach the CrashLens server on this computer. Start it (make dev or make demo), then try again."
  return plainText(raw.replace(/^\d{3}\s+/, '').replace(/\s*\((GET|POST|PUT|PATCH|DELETE) [^)]*\)\s*$/, '').trim())
}

const FIELD: Record<string, string> = {
  signal_state: 'Light colour', could_avoid: 'Could have stopped in time', ttc_s: 'Time until the other vehicle arrived (s)',
  crossed_stop_line: 'Reached the stop line', over_at_impact: 'Over the center line at the impact', stopped: 'Stopped',
  impact_type: 'Kind of impact', other: 'Other driver', within_braking_uncertainty: 'Within the braking margin',
}
const UNIT: [RegExp, string][] = [[/_mph$/, ' (mph)'], [/_ms$/, ' (m/s)'], [/_deg$/, ' (°)'], [/_m$/, ' (m)'], [/_s$/, ' (s)'], [/_g$/, ' (g)']]

/** A value's name as a form label: "stop_distance_m" -> "Stop distance (m)". */
export function fieldLabel(name: string): string {
  if (FIELD[name]) return FIELD[name]
  let unit = ''
  let base = name
  for (const [rx, u] of UNIT)
    if (rx.test(base)) {
      unit = u
      base = base.replace(rx, '')
      break
    }
  return Cap(words(base)) + unit
}
