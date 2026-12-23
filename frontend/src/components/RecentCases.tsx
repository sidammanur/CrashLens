import { useEffect, useState } from 'react'
import { Skeleton } from './ui'
import { api } from '../api'
import { formatReceived, humanize } from '../lib/format'
import type { CaseMeta } from '../types'
import { plainError } from '../lib/plain'
import { myUploads } from '../lib/myCases'

/** This browser's own uploads that are still in the data folder (lib/myCases.ts), newest first. */
export function RecentCases({ onOpen }: { onOpen: (id: string) => void }) {
  const [cases, setCases] = useState<CaseMeta[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    let alive = true
    const mine = myUploads()
    if (mine.length === 0) { setCases([]); return } // nothing uploaded from this browser: nothing to ask for
    api.listCases()
      .then((c) => alive && setCases(c.filter((x) => !x.sample && mine.includes(x.case_id))
        .sort((a, b) => mine.indexOf(b.case_id) - mine.indexOf(a.case_id))))
      .catch((e: unknown) => alive && setError(plainError(e)))
    return () => { alive = false }
  }, [])
  return (
    <details aria-label="Recent cases" className="border-t border-line pt-3 text-sm">
      <summary className="cursor-pointer text-ink2">Earlier cases{cases ? ` (${cases.length})` : ''}</summary>
      {error && <p className="mt-2 text-bad">Could not load cases: {error}</p>}
      {!error && cases === null && <Skeleton label="Loading earlier cases" className="mt-2 h-16" />}
      {cases?.length === 0 && <p className="mt-2 text-ink3">None yet.</p>}
      <ul className="mt-2 divide-y divide-line">
        {cases?.map((c) => (
          <li key={c.case_id}>
            <button type="button" onClick={() => onOpen(c.case_id)} className="w-full py-2 text-left hover:bg-panel">
              <span className="font-mono text-sm text-accent-text">{c.case_id}</span>
              <span className="block text-xs text-ink2">{humanize(c.location_type)} · {formatReceived(c.received_at)}</span>
            </button>
          </li>
        ))}
      </ul>
    </details>
  )
}
