/** "How every rule was checked", split for reading: rules whose situation simply did not occur in this crash (not a
 * stop-sign junction, no left turn measured, not a rear-end impact…) go under "Not applicable here" with that reason;
 * the rest, which were checked against measured values, stay listed in full. Presentation only: the engine's own
 * reasons decide, nothing is re-judged here. */
import type { RuleDiagnostic } from '../types'

export interface NotApplicable { d: RuleDiagnostic; why: string }

const missingFact = (r: string) => r.match(/^missing: (\w+) for [AB] was not extracted/)?.[1]

function situationAbsent(reason: string, location: string): string | null {
  const fact = missingFact(reason)
  if (fact === 'stopped_at_stop_sign' && location !== 'intersection_stop') return 'not a stop-sign intersection'
  if (fact === 'signal_state_at_entry' && location !== 'intersection_signal') return 'not a signalised intersection'
  if (fact === 'turning_left' || fact === 'oncoming_ttc_s') return 'no left turn was measured'
  if (fact === 'lane_change') return 'no lane change was measured'
  if (fact === 'left_of_center') return 'no center line was marked'
  if (fact === 'following_time_gap') return 'the crash was not a rear-end impact'
  const m = reason.match(/^false: impact\.type = (\w+) for [AB] \(needs eq (\w+)\)/)
  if (m && m[2] === 'rear_end') return 'the crash was not a rear-end impact'
  return null
}

export function groupDiagnostics(diags: readonly RuleDiagnostic[], location: string) {
  const notApplicable: NotApplicable[] = []
  const checked: RuleDiagnostic[] = []
  for (const d of diags) {
    const why = d.fired ? null : d.reasons.map((r) => situationAbsent(r, location)).find((x) => x !== null) ?? null
    if (why) notApplicable.push({ d, why })
    else checked.push(d)
  }
  return { notApplicable, checked }
}
