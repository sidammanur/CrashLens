import { useEffect, useState } from 'react'
import { api } from '../../api'
import { rememberCase } from '../../lib/route'
import type { Verdict } from '../../types'
import { RuleCards } from '../RuleCards'
import { SplitBar } from '../SplitBar'
import { Skeleton } from '../ui'

/** Demo "Why is B responsible?": the bundled sample's real verdict block and rule cards. "Jump to moment" reports the
 * frame here (the window has no video); "Dispute" opens the case. Only when the sample is installed. */
export function DemoRules({ caseId }: { caseId: string | null }) {
  const [verdict, setVerdict] = useState<Verdict | null>(null)
  const [jumped, setJumped] = useState<number | null>(null)
  useEffect(() => {
    if (!caseId) return
    let alive = true
    api.getVerdict(caseId).then((v) => alive && setVerdict(v)).catch(() => undefined)
    return () => { alive = false }
  }, [caseId])
  if (!caseId) return <p className="p-6 text-sm text-slate-500">The sample case isn’t installed here (run <span className="font-mono">make demo</span>).</p>
  if (!verdict) return <Skeleton label="Loading the sample verdict" className="m-6 h-64" />
  return (
    <div className="max-h-[560px] overflow-y-auto bg-white">
      <SplitBar split={verdict.split} range={verdict.split_range} recovery={null}
                lowConfidence={verdict.confidence_level === 'low' ? verdict.confidence_reasons ?? [] : []} />
      <div className="border-t border-slate-800 px-6 pb-6">
        <RuleCards rules={verdict.fired_rules} facts={verdict.facts} onJump={(t) => setJumped(t)}
                   onDispute={() => { rememberCase(caseId); window.location.search = `?case=${caseId}` }} />
        {jumped !== null && (
          <p role="status" className="mt-4 font-mono text-xs text-accent">→ In the case, the video and the replay jump to t = {jumped.toFixed(1)} s.</p>
        )}
      </div>
    </div>
  )
}
