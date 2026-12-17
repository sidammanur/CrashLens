import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import type { Stage, Status } from '../types'

const POLL_MS = 1000
const MAX_FAILURES = 3
/** Stages where nothing moves until the user acts (or ever again). Polling stops here. */
export const RESTING: Stage[] = ['awaiting_impact', 'awaiting_calibration', 'failed', 'done']

export interface StatusState {
  status: Status | null
  /** true when the case has no pipeline status (a bundled results-only case). */
  missing: boolean
  error: string | null
  /** Resume polling (after the user triggers a transition). */
  restart: () => void
  /** Apply a status the server just returned (e.g. from POST /impact) without waiting for a poll. */
  apply: (s: Status) => void
}

export function useStatus(caseId: string): StatusState {
  const [status, setStatus] = useState<Status | null>(null)
  const [missing, setMissing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [nonce, setNonce] = useState(0)

  useEffect(() => {
    let alive = true
    let timer: ReturnType<typeof setTimeout> | undefined
    let failures = 0
    let checkedSample = false
    const tick = async () => {
      try {
        // a bundled sample is results-only: it has no pipeline progress to ask for
        if (failures === 0 && !checkedSample) {
          checkedSample = true
          const meta = await api.getCase(caseId).catch(() => null)
          if (!alive) return
          if (meta?.sample) return setMissing(true)
        }
        const s = await api.getStatus(caseId)
        if (!alive) return
        failures = 0
        setError(null)
        setMissing(false)
        setStatus(s)
        if (!RESTING.includes(s.stage)) timer = setTimeout(tick, POLL_MS)
      } catch (e) {
        if (!alive) return
        const msg = e instanceof Error ? e.message : String(e)
        if (msg.startsWith('404 ')) return setMissing(true)
        if (++failures >= MAX_FAILURES) return setError(msg)
        timer = setTimeout(tick, POLL_MS)
      }
    }
    void tick()
    return () => {
      alive = false
      if (timer) clearTimeout(timer)
    }
  }, [caseId, nonce])

  const restart = useCallback(() => setNonce((n) => n + 1), [])
  const apply = useCallback((s: Status) => { setStatus(s); setNonce((n) => n + 1) }, [])
  return { status, missing, error, restart, apply }
}
