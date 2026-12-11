import { plainText } from '../lib/plain'
import type { Status } from '../types'

const LABEL: Partial<Record<Status['stage'], string>> = {
  uploaded: 'Upload received',
  queued: 'Waiting for the case ahead to finish (one case is analysed at a time)',
  analyzing: 'Reading the video',
  extracting: 'Preparing the frames around the crash',
  detecting: 'Finding vehicles',
  reconstructing: 'Rebuilding the scene',
  judging: 'Checking traffic laws',
}

/** The reconstruction stage reports its steps in its message: show the matching step name. */
function stepLabel(status: Status): string {
  const msg = status.message ?? ''
  if (status.stage === 'detecting') return /following/i.test(msg) ? 'Following each vehicle' : 'Finding vehicles'
  if (status.stage === 'reconstructing') {
    if (/measuring the road/i.test(msg)) return 'Measuring the road'
    if (/speeds and positions/i.test(msg)) return 'Working out speeds and positions'
    return 'Rebuilding the scene'
  }
  return LABEL[status.stage] ?? 'Working'
}

export function ProcessingScreen({ status }: { status: Status | null }) {
  const pct = Math.round(status?.percent ?? 0)
  const label = status ? stepLabel(status) : 'Connecting'
  return (
    <section aria-label="Processing" className="max-w-2xl space-y-3 pt-4">
      <p className="text-lg font-medium" role="status">{label}…</p>
      <div
        role="progressbar" aria-label="Stage progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}
        className="h-2 overflow-hidden rounded-sm bg-slate-800"
      >
        <div className="h-full bg-amber-400" style={{ width: `${pct}%` }} />
      </div>
      <p className="text-sm text-slate-400">{status?.message ? plainText(status.message) : 'Waiting for the server'} · {pct}%</p>
    </section>
  )
}
