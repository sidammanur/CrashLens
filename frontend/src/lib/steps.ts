import type { Stage } from '../types'

/** The five steps someone sees in the local app (the backend's stages stay as they are; this is only the screen). */
export const STEPS = ['Clip', 'Moment', 'Lane', 'Other car', 'Result'] as const
export type StepIndex = 0 | 1 | 2 | 3 | 4

/** Which step a pipeline stage belongs to (the analysis counts toward Result, which it leads to). */
export function stepOf(stage: Stage | undefined, opts: { adjusting?: boolean; calibrating?: boolean; calStep?: 'lane' | 'other' } = {}): StepIndex {
  if (opts.adjusting) return 1
  if (opts.calibrating) return opts.calStep === 'other' ? 3 : 2
  switch (stage) {
    case 'awaiting_impact': return 1
    case 'awaiting_calibration': case 'detecting': return opts.calStep === 'other' ? 3 : 2
    case 'tracking': case 'reconstructing': case 'judging': case 'done': return 4
    case 'uploaded': case 'queued': return 0
    default: return 1 // analyzing or extracting: on the way to the moment
  }
}
