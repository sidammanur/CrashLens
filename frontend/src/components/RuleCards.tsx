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
    <section aria-label="Rules that fired" className="border-t border-slate-800">
      {rules.length === 0 && (
        <p className="border-b border-slate-800 py-6 text-slate-500">
          Nothing in the evidence triggered a Texas rule. That is not the same as "nobody was at fault".
        </p>
      )}
      {dropped.length > 0 && (
        <p role="status" className="mt-4 rounded-lg border border-emerald-700 bg-emerald-950 p-3 text-sm text-emerald-200">
          No longer firing after your dispute: {dropped.map((d) => `${d.title} (${d.charges})`).join(', ')}
        </p>
      )}
      {rules.map((r, k) => (
        <RuleCard key={`${r.rule_id}-${r.charges}`} index={k + 1} rule={r} facts={facts} onJump={onJump} onDispute={onDispute} />
      ))}
    </section>
  )
}
