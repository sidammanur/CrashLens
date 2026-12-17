import type { Stage } from '../types'

/** The steps of a case, in the real order. The upload form is steps 1-2; lane calibration and picking the other
 * vehicle (3-4) share one screen; evidence can be added before the first verdict (optional, while the analysis runs)
 * and on the results page. */
export const STEPS = ['Video', 'About the crash', 'Impact', 'Calibrate', 'Other vehicle', 'Evidence (optional)', 'Results & evidence'] as const

/** Which step(s) a pipeline stage belongs to, as [first, last] (the processing stages count toward the step they lead to). */
export function stepOf(stage: Stage | undefined, opts: { adjusting?: boolean; calibrating?: boolean; evidence?: boolean } = {}): [number, number] {
  if (opts.adjusting) return [2, 2]
  if (opts.calibrating) return [3, 4]
  if (opts.evidence) return [5, 5]
  switch (stage) {
    case 'awaiting_calibration': case 'detecting': return [3, 4]
    case 'tracking': case 'reconstructing': case 'judging': case 'done': return [6, 6]
    default: return [2, 2] // uploaded, queued, analyzing, awaiting the impact, extracting
  }
}
