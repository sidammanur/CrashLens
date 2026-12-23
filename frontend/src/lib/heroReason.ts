/** Why the hero's verdict is what it is at a given gap, in words, from the engine's own output for that step and the
 * rule's own limit (backend/scripts/hero_gap_sweep.py records both). Past the limit there's no verdict because the
 * left-turn rule doesn't hold and no other rule fires: the gap is long enough, not the evidence too weak. */
export interface ReasonStep { gap_s: number; left_turn_rule: string; fired: string[] }
export interface ReasonSweep { rule_threshold_s: number; margin_sigma: number; gap_sigma_s: number }

export function heroReason(step: ReasonStep, sweep: ReasonSweep): string | null {
  if (step.left_turn_rule === 'applies' || step.fired.length > 0) return null
  const cut = sweep.rule_threshold_s - sweep.margin_sigma * sweep.gap_sigma_s
  return `It needs the oncoming car under ${sweep.rule_threshold_s.toFixed(1)} s away, even with the gap's ${sweep.gap_sigma_s.toFixed(2)} s `
    + `measurement error counted twice: under ${cut.toFixed(2)} s. No other rule applies, so there's no verdict.`
}
