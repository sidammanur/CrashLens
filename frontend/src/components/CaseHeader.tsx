import { locationLabel } from '../lib/format'
import type { CaseMeta } from '../types'

/** Bundled cases written by hand when the project was scaffolded (`366a213`): no video was analyzed, so the page says so. */
export const MADE_UP = new Set(['demo-left-turn'])

/** The case's title (where it happened, which vehicle is yours) and its evidence identity. */
export function CaseHeader({ meta }: { meta: CaseMeta }) {
  return (
    <header className="pt-8 font-road text-road-ink2">
      {/* one line of context above the verdict, which is the page's heading */}
      {MADE_UP.has(meta.case_id) && (
        <p role="note" className="road-label mb-2 inline-block rounded-road border border-road-ink px-2 py-1 text-road-ink">
          Made-up example: these facts were written by hand, not measured from a video.
        </p>
      )}
      <p className="road-small">
        <span className="road-label text-road-ink">{locationLabel(meta.location_type)}{meta.sample ? ' (sample)' : ''}</span>
        {' '}Case <span className="font-road-mono">{meta.case_id}</span>, you are driver {meta.user_vehicle}
      </p>
    </header>
  )
}
