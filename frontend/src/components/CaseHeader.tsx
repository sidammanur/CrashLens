import { locationLabel } from '../lib/format'
import type { CaseMeta } from '../types'

/** The case's title (where it happened, which vehicle is yours) and its evidence identity. */
export function CaseHeader({ meta }: { meta: CaseMeta }) {
  return (
    <header className="pt-8 font-road text-road-ink2">
      {/* one line of context above the verdict, which is the page's heading */}
      <p className="road-small">
        <span className="road-label text-road-ink">{locationLabel(meta.location_type)}{meta.sample ? ' (sample)' : ''}</span>
        {' '}Case <span className="font-road-mono">{meta.case_id}</span>, you are driver {meta.user_vehicle}
      </p>
    </header>
  )
}
