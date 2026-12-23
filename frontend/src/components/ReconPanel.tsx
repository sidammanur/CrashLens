import { Fragment } from 'react'
import { plainText, reconLines } from '../lib/plain'
import type { ReconReport } from '../types'

/** How much to trust the reconstruction: shown openly next to the replay. */
export function ReconPanel({ report, onRecalibrate }: { report: ReconReport; onRecalibrate?: () => void }) {
  const pct = Math.round(report.confidence * 100)
  const tone = pct >= 75 ? 'text-emerald-300' : pct >= 55 ? 'text-warn' : 'text-red-300'
  return (
    <section aria-label="Reconstruction quality" className="space-y-2 rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm">
      <div className="flex items-baseline justify-between">
        <h3 className="font-semibold">How reliable the rebuilt scene is</h3>
        <span className={`font-mono text-lg ${tone}`}>{pct}%</span>
      </div>
      <dl className="grid grid-cols-1 gap-x-3 gap-y-1 text-slate-300 sm:grid-cols-[minmax(0,16rem)_minmax(0,1fr)]">
        {reconLines(report).map(([k, v]) => (
          <Fragment key={k}>
            <dt className="text-slate-500">{k}</dt>
            <dd>{v}</dd>
          </Fragment>
        ))}
        {report.overlay_check && (
          <>
            <dt className="text-slate-500">Your speed vs the dashcam's speed display</dt>
            <dd data-testid="overlay-check" className={report.overlay_check.flagged ? 'text-red-300' : undefined}>
              {report.overlay_check.compared === false ? <span className="text-warn-ink">not compared: {plainText(report.overlay_check.reason ?? '')}</span> : <>
              {cmp('clip', report.overlay_check)}
              {report.overlay_check.near_impact && <>; {cmp('last 2 s before impact', report.overlay_check.near_impact)}</>}
              {report.overlay_check.used_for_calibration
                ? '; used to set the distances, so it is no check'
                : report.overlay_check.flagged
                  ? ` · over ${Math.round(report.overlay_check.max_disagreement * 100)} %: flagged`
                  : '; agrees'}
              </>}
            </dd>
          </>
        )}
      </dl>
      {report.warnings.length > 0 && (
        <ul className="list-disc space-y-1 pl-5 text-warn-ink">
          {report.warnings.map((w) => <li key={w}>{plainText(w)}</li>)}
        </ul>
      )}
      {onRecalibrate && (
        <button type="button" onClick={onRecalibrate} className="text-amber-300 underline underline-offset-2">
          Adjust the calibration
        </button>
      )}
    </section>
  )
}

function cmp(label: string, c: { reconstructed_mph_median: number; overlay_mph_median: number; disagreement: number | null }) {
  const d = c.disagreement === null ? '' : ` (${Math.round(c.disagreement * 100)} %)`
  return `${label}: ${Math.round(c.reconstructed_mph_median)} vs ${Math.round(c.overlay_mph_median)} mph${d}`
}
