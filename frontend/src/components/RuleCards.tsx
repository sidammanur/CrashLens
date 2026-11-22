import { useEffect, useRef, useState } from 'react'
import type { Fact, FiredRule } from '../types'
import { RuleCard } from './RuleCard'

interface Props {
  rules: FiredRule[]
  facts: Fact[]
  onJump: (t: number) => void
  onDispute: (fact: Fact) => void
}

export function RuleCards({ rules, facts, onJump, onDispute }: Props) {
  const previous = useRef<FiredRule[]>(rules)
  const [dropped, setDropped] = useState<FiredRule[]>([])
  useEffect(() => {
    setDropped(
      previous.current.filter((p) => !rules.some((r) => r.rule_id === p.rule_id && r.charges === p.charges)),
    )
    previous.current = rules
  }, [rules])

  return (
    <section aria-label="Rules that fired" className="space-y-2">
      <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Why: the rules that applied</h2>
      {rules.length === 0 && (
        <p className="rounded-md border border-dashed border-slate-700 p-3 text-sm text-slate-400">
          Nothing in the evidence triggered a Texas rule. That is not the same as "nobody was at fault".
        </p>
      )}
      {dropped.length > 0 && (
        <p role="status" className="rounded-md border border-emerald-700/50 bg-emerald-950/30 p-2 text-xs text-emerald-200">
          No longer firing after your dispute: {dropped.map((d) => `${d.title} (${d.charges})`).join(', ')}
        </p>
      )}
      {rules.map((r) => (
        <RuleCard key={`${r.rule_id}-${r.charges}`} rule={r} facts={facts} onJump={onJump} onDispute={onDispute} />
      ))}
    </section>
  )
}
