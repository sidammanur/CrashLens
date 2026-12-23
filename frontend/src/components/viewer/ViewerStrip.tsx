import { seenHudSignals, STATE_TEXT } from '../../lib/signals'
import { useReplay } from '../../store'
import type { Scene } from '../../types'

const STATE_WORD: Record<string, string> = { red: 'Red', yellow: 'Yellow', green: 'Green', green_arrow: 'Green arrow', unknown: 'Not seen yet' }

/** Under the video, never over it: each driver's light (once it has been seen or worked out) and both speeds, so no
 * label sits under the Compare divider or its handle, or covers a signal head, at any width or in any mode. */
export function ViewerStrip({ scene, inferred, a, b, impact }: {
  scene: Scene; inferred: string[]; a: number | null; b: number | null; impact: boolean
}) {
  const t = useReplay((s) => s.t)
  const rows = seenHudSignals(scene.signals, inferred, t)
  const fmt = (v: number) => `${Math.round(v)} mph`
  if (rows.length === 0 && a === null && b === null && !impact) return null
  return (
    <div data-testid="viewer-strip" className="road-small flex flex-wrap items-center gap-x-5 gap-y-1 rounded-road bg-road-asphalt px-3 py-2 font-road text-road-page">
      {rows.map((r) => (
        <span key={r.id} className="flex items-center gap-2" data-testid={`light-${r.faces}`}>
          {r.faces}&apos;s light <span className="road-label" style={{ color: STATE_TEXT[r.state] }}>{STATE_WORD[r.state] ?? r.state}</span>
          {r.inferred && <span className="text-road-line">(inferred)</span>}
        </span>
      ))}
      {a !== null && <span className="road-value">A {fmt(a)}</span>}
      {b !== null && <span className="road-value">B {fmt(b)}</span>}
      {impact && <span className="road-label rounded-road bg-road-b px-2 text-white">Impact</span>}
    </div>
  )
}
