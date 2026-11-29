import { humanize } from '../lib/format'
import type { Status } from '../types'

const LABEL: Partial<Record<Status['stage'], string>> = {
  uploaded: 'Upload received',
  queued: 'Waiting for the case ahead to finish (one case is analysed at a time)',
  analyzing: 'Analyzing video',
  extracting: 'Extracting frames',
  detecting: 'Detecting vehicles and traffic lights (YOLO11 + ByteTrack)',
  reconstructing: 'Reconstructing the crash in 3D',
  judging: 'Measuring facts and applying Texas traffic law',
}

export function ProcessingScreen({ status }: { status: Status | null }) {
  const pct = Math.round(status?.percent ?? 0)
  const label = status ? (LABEL[status.stage] ?? humanize(status.stage)) : 'Connecting'
  return (
    <section aria-label="Processing" className="max-w-2xl space-y-3 pt-4">
      <p className="text-lg font-medium" role="status">{label}…</p>
      <div
        role="progressbar" aria-label="Stage progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}
        className="h-2 overflow-hidden rounded-sm bg-slate-800"
      >
        <div className="h-full bg-amber-400" style={{ width: `${pct}%` }} />
      </div>
      <p className="text-sm text-slate-400">{status?.message ?? 'Waiting for the server'} · {pct}%</p>
    </section>
  )
}
