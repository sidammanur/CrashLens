import { useEffect, useState } from 'react'
import { api } from '../api'
import { formatReceived, humanize } from '../lib/format'
import type { CaseMeta } from '../types'

export function RecentCases({ onOpen }: { onOpen: (id: string) => void }) {
  const [cases, setCases] = useState<CaseMeta[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    let alive = true
    api.listCases()
      .then((c) => alive && setCases(c))
      .catch((e: unknown) => alive && setError(e instanceof Error ? e.message : String(e)))
    return () => { alive = false }
  }, [])
  return (
    <aside aria-label="Recent cases" className="space-y-2">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-400">Recent cases</h2>
      {error && <p className="text-sm text-red-300">Could not load cases: {error}</p>}
      {!error && cases === null && <p className="text-sm text-slate-500">Loading…</p>}
      {cases?.length === 0 && <p className="text-sm text-slate-500">No cases yet. Your first upload will appear here.</p>}
      <ul className="divide-y divide-slate-800">
        {cases?.map((c) => (
          <li key={c.case_id}>
            <button type="button" onClick={() => onOpen(c.case_id)} className="w-full py-2 text-left hover:bg-slate-900">
              <span className="font-mono text-sm text-amber-300">{c.case_id}</span>
              <span className="block text-xs text-slate-400">{humanize(c.location_type)} · {formatReceived(c.received_at)}</span>
            </button>
          </li>
        ))}
      </ul>
    </aside>
  )
}
