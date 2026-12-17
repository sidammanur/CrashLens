import { describe, expect, it } from 'vitest'
import type { RuleDiagnostic } from '../types'
import { groupDiagnostics } from './diagnostics'

const d = (rule_id: string, reasons: string[], fired = false, driver: 'A' | 'B' = 'A'): RuleDiagnostic =>
  ({ rule_id, title: rule_id, driver, fired, reasons })
const missing = (fact: string) => `missing: ${fact} for A was not extracted; it is produced somewhere (reconstruction)`

describe('groupDiagnostics ("Not applicable here")', () => {
  it('puts rules whose situation did not occur here under "not applicable", each with the reason in words', () => {
    const g = groupDiagnostics([
      d('stop_sign', [missing('stopped_at_stop_sign')]),
      d('red_light', ['false: signal_state_at_entry.signal_state = green for A (needs eq red)']),
      d('following', ['false: impact.type = angle for A (needs eq rear_end)', missing('following_time_gap')]),
      d('left_turn', [missing('turning_left')]),
      d('centre', [missing('left_of_center')]),
      d('speed', ['false: speed_over_limit.over_mph = 3 for A (needs gt 5)']),
    ], 'intersection_signal')
    expect(g.notApplicable.map((x) => [x.d.rule_id, x.why])).toEqual([
      ['stop_sign', 'not a stop-sign intersection'],
      ['following', 'the crash was not a rear-end impact'],
      ['left_turn', 'no left turn was measured'],
      ['centre', 'no centre line was marked'],
    ])
    expect(g.checked.map((x) => x.rule_id)).toEqual(['red_light', 'speed'])
  })
  it('keeps a signal rule checked at a signalised intersection, and not applicable elsewhere', () => {
    const r = [d('red_light', [missing('signal_state_at_entry')])]
    expect(groupDiagnostics(r, 'intersection_signal').checked).toHaveLength(1)
    expect(groupDiagnostics(r, 'multilane_road').notApplicable[0].why).toBe('not a signalised intersection')
  })
  it('never hides a rule that fired', () => {
    expect(groupDiagnostics([d('stop_sign', [missing('stopped_at_stop_sign')], true)], 'intersection_signal').checked).toHaveLength(1)
  })
})
