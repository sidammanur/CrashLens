import { useCallback, useEffect, useState } from 'react'
import { api, evidenceUrl, exportUrl } from '../../api'
import type { EvidenceItem, EvidenceKind, EvidenceList, PoliceReport } from '../../types'
import { PhotoAnnotator } from './PhotoAnnotator'
import { PoliceReportForm } from './PoliceReportForm'
import { WitnessForm } from './WitnessForm'
import { plainError } from '../../lib/plain'

const KINDS: [EvidenceKind, string][] = [['police_report', 'Police crash report (PDF or photo)'], ['photo', 'Photo'],
  ['witness', 'Witness statement'], ['video', 'Second video (stored, not analysed)'], ['other', 'Other document']]
const field = 'w-full rounded-sm border border-slate-700 bg-slate-950 px-2 py-1 text-xs focus:border-amber-400 focus:outline-none'

function timeCheck(it: EvidenceItem): string | null {
  const c = it.time_check
  if (!c) return null
  if (c.status === 'no_exif_time') return 'No time in the photo’s metadata.'
  if (c.status === 'no_crash_time') return `Taken ${it.exif?.taken_at}; enter the crash time to compare.`
  const h = c.hours_from_crash ?? 0
  const when = `${Math.abs(h)} h ${h < 0 ? 'before' : 'after'} the crash`
  return c.status === 'mismatch' ? `Taken ${when}: more than 24 h apart, check it is from this crash.` : `Taken ${when}.`
}

/** Outside evidence for the case: everything stays on this machine. Each item: upload, preview, type, note, hash,
 * structured annotation (which is what turns it into facts), and delete with confirmation. */
export function EvidencePanel({ caseId, onChanged }: { caseId: string; onChanged: () => void }) {
  const [list, setList] = useState<EvidenceList | null>(null)
  const [kind, setKind] = useState<EvidenceKind>('photo')
  const [file, setFile] = useState<File | null>(null)
  const [note, setNote] = useState('')
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [confirming, setConfirming] = useState<string | null>(null)
  const [editing, setEditing] = useState<string | null>(null)
  const [personal, setPersonal] = useState(false)
  const [crash, setCrash] = useState('')

  const load = useCallback(() => api.listEvidence(caseId).then((l) => { setList(l); setCrash(l.crash_time?.value.slice(0, 16) ?? '') })
    .catch((e: unknown) => setError(String(e))), [caseId])
  useEffect(() => { void load() }, [load])
  const changed = async () => { await load(); onChanged() }
  const run = async (f: () => Promise<unknown>) => {
    setBusy(true); setError(null)
    try { await f(); await changed() } catch (e) { setError(plainError(e)) } finally { setBusy(false) }
  }
  const add = () => run(async () => {
    const form = new FormData()
    form.set('kind', kind)
    if (note.trim()) form.set('note', note.trim())
    if (kind === 'witness' && text.trim()) form.set('text', text.trim())
    if (file) form.set('file', file)
    await api.addEvidence(caseId, form)
    setFile(null); setNote(''); setText('')
  })
  const save = (id: string, body: unknown) => run(async () => { await api.annotateEvidence(caseId, id, body); setEditing(null) })

  return (
    <section aria-label="Evidence" className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm">
      <h2 className="text-base font-semibold">Add evidence</h2>
      <p className="rounded bg-slate-950/60 p-2 text-xs text-slate-300">
        Uploads stay on this machine: nothing is sent anywhere. Each file is hashed (SHA-256) when it arrives. Evidence
        adds context or fills what the video can&apos;t see; it never silently overrides what the video measured.
      </p>
      <div className="grid gap-2 sm:grid-cols-2">
        <label className="block text-xs">Evidence type
          <select aria-label="Evidence type" className={field} value={kind} onChange={(e) => setKind(e.target.value as EvidenceKind)}>
            {KINDS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </label>
        <label className="block text-xs">File
          <input aria-label="File" type="file" className={field} accept=".pdf,.jpg,.jpeg,.png,.heic,.mp4,.mov"
                 onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        </label>
        {kind === 'witness' && (
          <label className="block text-xs sm:col-span-2">Or type the statement
            <textarea aria-label="Statement text" className={field} rows={3} value={text} onChange={(e) => setText(e.target.value)} />
          </label>
        )}
        <label className="block text-xs sm:col-span-2">Note (optional)
          <input aria-label="Note (optional)" className={field} value={note} onChange={(e) => setNote(e.target.value)} />
        </label>
      </div>
      <button type="button" disabled={busy || (!file && !(kind === 'witness' && text.trim()))} onClick={() => void add()}
              className="rounded bg-amber-400 px-3 py-1.5 text-sm font-semibold text-slate-950 disabled:opacity-40">Add evidence</button>
      {error && <p role="alert" className="text-xs text-red-300">{error}</p>}

      <label className="block text-xs">Crash date and time (to compare photo times with)
        <input aria-label="Crash time for photo checks" type="datetime-local" className={field} value={crash}
               disabled={list?.crash_time?.source === 'police_report'}
               onChange={(e) => setCrash(e.target.value)} onBlur={() => crash && run(() => api.setCrashTime(caseId, `${crash}:00`))} />
        {list?.crash_time?.source === 'police_report' && <span className="text-slate-500">From the police report.</span>}
      </label>

      <ul className="space-y-2">
        {(list?.items ?? []).map((it) => (
          <li key={it.id} aria-label={`Evidence ${it.id}`} className="space-y-1 rounded border border-slate-800 bg-slate-950/40 p-2 text-xs">
            <div className="flex items-start gap-2">
              {it.preview && <img src={evidenceUrl(caseId, it.id, true)} alt={`Preview of ${it.id}`} className="h-16 w-24 rounded object-cover" />}
              <div className="min-w-0 flex-1">
                <p className="font-medium">{it.id} · {KINDS.find((k) => k[0] === it.kind)?.[1]} {it.annotation ? '· annotated' : '· not annotated yet'}</p>
                <p className="text-slate-400">{it.filename ?? 'typed statement'} · received {it.received_at}</p>
                <p className="break-all font-mono text-[10px] text-slate-500" title="SHA-256">{it.sha256}</p>
                {it.note && <p>Note: {it.note}</p>}
                {it.status_note && <p className="text-slate-400">{it.status_note}</p>}
                {timeCheck(it) && <p className={it.time_check?.status === 'mismatch' ? 'text-amber-300' : 'text-slate-400'}>{timeCheck(it)}</p>}
                {it.exif?.gps && <p className="text-slate-400">Has GPS in its metadata (kept in the original; stripped from any export).</p>}
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              {it.mime && <a href={evidenceUrl(caseId, it.id)} target="_blank" rel="noreferrer" className="text-amber-300 underline">Open</a>}
              {['photo', 'police_report', 'witness'].includes(it.kind) && (
                <button type="button" className="text-amber-300 underline" onClick={() => setEditing(editing === it.id ? null : it.id)}>
                  {it.annotation ? 'Edit annotation' : 'Annotate'}
                </button>
              )}
              {confirming === it.id ? (
                <>
                  <button type="button" className="text-red-300 underline" onClick={() => { setConfirming(null); void run(() => api.deleteEvidence(caseId, it.id)) }}>
                    Yes, delete {it.id}
                  </button>
                  <button type="button" className="underline" onClick={() => setConfirming(null)}>Keep it</button>
                </>
              ) : (
                <button type="button" className="text-red-300 underline" onClick={() => setConfirming(it.id)}>Delete</button>
              )}
            </div>
            {editing === it.id && it.kind === 'photo' && (
              <PhotoAnnotator initial={it.annotation as never} onSave={(a) => void save(it.id, a)} onCancel={() => setEditing(null)} />
            )}
            {editing === it.id && it.kind === 'police_report' && (
              <PoliceReportForm caseId={caseId} itemId={it.id} initial={it.annotation as PoliceReport | null}
                                onSave={(a) => void save(it.id, a)} onCancel={() => setEditing(null)} />
            )}
            {editing === it.id && it.kind === 'witness' && (
              <WitnessForm initial={it.annotation as never} onSave={(a) => void save(it.id, a)} onCancel={() => setEditing(null)} />
            )}
          </li>
        ))}
      </ul>

      <div className="flex flex-wrap items-center gap-3 border-t border-slate-800 pt-3 text-xs">
        <a href={exportUrl(caseId, personal)} className="rounded border border-slate-600 px-2 py-1 hover:bg-slate-800">Export report (ZIP)</a>
        <label className="flex items-center gap-1">
          <input type="checkbox" checked={personal} onChange={(e) => setPersonal(e.target.checked)} />
          Include personal data (names, dates of birth, addresses, licence and plate numbers, photos)
        </label>
        <span className="text-slate-500">Exported photos never carry EXIF or GPS.</span>
      </div>
    </section>
  )
}
