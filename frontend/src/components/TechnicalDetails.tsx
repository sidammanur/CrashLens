import { evidenceWindow, formatFields, formatReceived } from '../lib/format'
import type { ReconReport, Verdict } from '../types'

const Row = ({ k, v }: { k: string; v: React.ReactNode }) => (
  <>
    <dt className="text-slate-500">{k}</dt>
    <dd className="font-mono">{v}</dd>
  </>
)

type Corner = { corner: string; snapped: boolean; reason: string | null }

/**
 * The raw values behind the plain-language screen, for power users and debugging: fact IDs and fields, the rules
 * engine's own reasons, and the camera numbers. Collapsed by default and styled as secondary. Tool names are allowed
 * here (see frontend/src/copy/banned-terms.json); labels stay readable.
 */
export function TechnicalDetails({ verdict, recon, receivedAt }: { verdict: Verdict; recon: ReconReport | null; receivedAt?: string }) {
  const corners = ((recon as (ReconReport & { corners?: Corner[] }) | null)?.corners ?? []).filter((c) => !c.snapped)
  return (
    <details data-technical-details className="acc text-xs text-slate-400">
      <summary>Technical details</summary>
      <div className="space-y-4 pb-6">
        {recon && (
          <section aria-label="Camera and tracking">
            <h3 className="mb-1 font-semibold text-slate-400">Camera and tracking</h3>
            <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
              <Row k="Lane-line calibration" v={`${recon.corners_snapped ?? 0} of 4 corners matched to lane paint`} />
              {corners.map((c) => <Row key={c.corner} k={`Corner ${c.corner.replace('-', ' ')}`} v={c.reason ?? 'not matched'} />)}
              <Row k="Focal length" v={`${recon.focal_px.toFixed(0)} px (${recon.focal_source === 'homography' ? 'from the road-plane homography' : 'assumed lens'})`} />
              <Row k="Camera height" v={recon.camera_height_m === null ? 'unknown' : `${recon.camera_height_m.toFixed(3)} m`} />
              <Row k="Own-motion steps measured" v={`${recon.ego_frames_ok} of ${recon.ego_frames_total}`} />
              <Row k="Other vehicle track" v={`#${recon.other_track} (${recon.other_cls}), ${recon.other_frames} frames (YOLO11 + ByteTrack)`} />
              <Row k="Signal source" v={recon.signal_source} />
              <Row k="Reconstruction confidence" v={recon.confidence.toFixed(2)} />
              {recon.impact_gap_m != null && <Row k="Footprint gap at impact" v={`${recon.impact_gap_m.toFixed(2)} m`} />}
            </dl>
          </section>
        )}
        <section aria-label="Raw facts">
          <h3 className="mb-1 font-semibold text-slate-400">Facts (raw)</h3>
          <table className="w-full text-left">
            <thead><tr>{['ID', 'Driver', 'Type', 'Value', 'Window', 'Method', 'Conf.'].map((h) => <th key={h} className="pr-2 font-medium">{h}</th>)}</tr></thead>
            <tbody>
              {verdict.facts.map((f) => (
                <tr key={f.id} className="align-top">
                  <td className="pr-2 font-mono">{f.id}</td>
                  <td className="pr-2">{f.actor}</td>
                  <td className="pr-2 font-mono">{f.type}</td>
                  <td className="pr-2 font-mono">{formatFields(f.value)}</td>
                  <td className="pr-2">{evidenceWindow(f.evidence) ?? ''}</td>
                  <td className="pr-2">{String(f.evidence.method ?? f.source)}</td>
                  <td className="pr-2 font-mono">{f.confidence.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        {verdict.diagnostics && verdict.diagnostics.length > 0 && (
          <section aria-label="Rules engine reasons">
            <h3 className="mb-1 font-semibold text-slate-400">Rules engine (raw reasons)</h3>
            <ul className="space-y-1">
              {verdict.diagnostics.map((d) => (
                <li key={`${d.rule_id}-${d.driver}`}>
                  <span className="font-mono">{d.rule_id}</span> / {d.driver}: {d.fired ? 'fired' : 'did not fire'}
                  <ul className="ml-4 list-disc font-mono">{d.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
                </li>
              ))}
            </ul>
          </section>
        )}
        {(verdict.confidence_reasons ?? []).length > 0 && (
          <section aria-label="Confidence reasons">
            <h3 className="mb-1 font-semibold text-slate-400">Low-confidence reasons (raw)</h3>
            <ul className="ml-4 list-disc font-mono">{(verdict.confidence_reasons ?? []).map((r) => <li key={r}>{r}</li>)}</ul>
          </section>
        )}
        <p>Evidence SHA-256 <span className="break-all font-mono">{verdict.evidence_sha256}</span></p>
        {receivedAt && <p>Received <span className="font-mono">{formatReceived(receivedAt)}</span></p>}
      </div>
    </details>
  )
}
