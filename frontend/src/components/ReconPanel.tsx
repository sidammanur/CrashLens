import type { ReconReport } from '../types'

/** How much to trust the reconstruction: shown openly next to the replay. */
export function ReconPanel({ report, onRecalibrate }: { report: ReconReport; onRecalibrate?: () => void }) {
  const pct = Math.round(report.confidence * 100)
  const tone = pct >= 75 ? 'text-emerald-300' : pct >= 55 ? 'text-amber-300' : 'text-red-300'
  return (
    <section aria-label="Reconstruction quality" className="space-y-2 rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm">
      <div className="flex items-baseline justify-between">
        <h3 className="font-semibold">Reconstruction quality</h3>
        <span className={`font-mono text-lg ${tone}`}>{pct}%</span>
      </div>
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-slate-300">
        <dt className="text-slate-500">Camera</dt>
        <dd>
          {report.camera_height_m !== null ? `${report.camera_height_m.toFixed(2)} m up` : 'height unknown'} ·{' '}
          {report.focal_source === 'homography' ? 'lens measured from the road' : 'lens assumed (110°)'}
          {report.corners_snapped ? ` · ${report.corners_snapped} of 4 corners snapped to the lane paint` : ''}
        </dd>
        <dt className="text-slate-500">Own motion</dt>
        <dd>measured on {report.ego_frames_ok} of {report.ego_frames_total} frame pairs</dd>
        <dt className="text-slate-500">Other vehicle</dt>
        <dd>{report.other_cls}, tracked in {report.other_frames} frames</dd>
        <dt className="text-slate-500">Traffic light</dt>
        <dd>
          {report.signal_source === 'detected' ? 'colour read from the video' : 'not visible'}
          {report.signals_inferred.length > 0 && ' · the other driver’s light is inferred from the signal phase'}
        </dd>
        {report.overlay_check && (
          <>
            <dt className="text-slate-500">Own speed vs overlay</dt>
            <dd data-testid="overlay-check" className={report.overlay_check.flagged ? 'text-red-300' : undefined}>
              {report.overlay_check.compared === false ? <span className="text-amber-200/90">not compared: {report.overlay_check.reason}</span> : <>
              {cmp('clip', report.overlay_check)}
              {report.overlay_check.near_impact && <> · {cmp('last 2 s before impact', report.overlay_check.near_impact)}</>}
              {report.overlay_check.used_for_calibration
                ? ' · used to set the scale, so not a check'
                : report.overlay_check.flagged
                  ? ` · over ${Math.round(report.overlay_check.max_disagreement * 100)} %: flagged`
                  : ' · agrees'}
              </>}
            </dd>
          </>
        )}
      </dl>
      {report.warnings.length > 0 && (
        <ul className="list-disc space-y-0.5 pl-5 text-amber-200/90">
          {report.warnings.map((w) => <li key={w}>{w}</li>)}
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
