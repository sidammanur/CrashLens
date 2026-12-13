import type { Stage } from '../types'

/** The steps of a case, as the stepper shows them. */
export const STEPS = ['Upload', 'Impact', 'Mark the lane', 'Results'] as const

/** Which step a pipeline stage belongs to (the processing stages count toward the step they lead to). */
export function stepOf(stage: Stage | undefined, opts: { adjusting?: boolean; calibrating?: boolean } = {}): number {
  if (opts.adjusting) return 1
  if (opts.calibrating) return 2
  switch (stage) {
    case 'uploaded': case 'queued': case 'analyzing': return 0
    case 'awaiting_impact': case 'extracting': return 1
    case 'awaiting_calibration': case 'detecting': return 2
    case 'tracking': case 'reconstructing': case 'judging': case 'done': return 3
    default: return 0
  }
}
