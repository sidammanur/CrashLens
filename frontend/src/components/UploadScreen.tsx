import { useRef, useState, type DragEvent, type FormEvent } from 'react'
import { uploadCase, type UploadFields } from '../api'
import { ACCEPT, validateFile } from '../lib/upload'
import type { CaseMeta, UploadResponse } from '../types'
import { RecentCases } from './RecentCases'

const LOCATIONS: { value: CaseMeta['location_type']; label: string }[] = [
  { value: 'intersection_signal', label: 'Intersection with traffic lights' },
  { value: 'intersection_stop', label: 'Intersection with stop signs' },
  { value: 'multilane_road', label: 'Multi-lane road' },
  { value: 'parking_lot', label: 'Parking lot' },
]

const field = 'w-full rounded-sm border border-slate-700 bg-slate-900 px-2 py-1.5 text-sm focus:border-amber-400 focus:outline-none'

interface Props {
  onUploaded: (id: string) => void
  onOpen: (id: string) => void
}

export function UploadScreen({ onUploaded, onOpen }: Props) {
  const [file, setFile] = useState<File | null>(null)
  const [fileError, setFileError] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const [location, setLocation] = useState<CaseMeta['location_type']>('intersection_signal')
  const [vehicle, setVehicle] = useState<'A' | 'B'>('A')
  const [description, setDescription] = useState('')
  const [limit, setLimit] = useState('')
  const [weather, setWeather] = useState('')
  const [surface, setSurface] = useState<'dry' | 'wet' | ''>('')
  const [progress, setProgress] = useState<number | null>(null)
  const [done, setDone] = useState<UploadResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const picker = useRef<HTMLInputElement>(null)

  const choose = (f: File | undefined) => {
    if (!f) return
    const problem = validateFile(f)
    setFileError(problem)
    setFile(problem ? null : f)
  }
  const onDrop = (e: DragEvent) => {
    e.preventDefault()
    setDragging(false)
    choose(e.dataTransfer.files[0])
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (!file || progress !== null) return
    setError(null)
    setProgress(0)
    const fields: UploadFields = { location_type: location, user_vehicle: vehicle, description, posted_limit_mph: limit, weather, surface }
    try {
      const res = await uploadCase(file, fields, setProgress)
      setDone(res)
      setTimeout(() => onUploaded(res.case_id), 1200) // let the user see the hash first
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
      setProgress(null)
    }
  }

  const busy = progress !== null
  return (
    <div className="grid gap-8 pt-2 lg:grid-cols-[minmax(0,640px)_minmax(260px,1fr)]">
      <form onSubmit={submit} className="space-y-5" aria-label="Upload dashcam video">
        <div
          onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`rounded border-2 border-dashed p-6 text-center transition-colors ${dragging ? 'border-amber-400 bg-amber-400/5' : 'border-slate-700'}`}
        >
          <input
            ref={picker} id="video-file" type="file" accept={ACCEPT} className="sr-only" disabled={busy}
            onChange={(e) => choose(e.target.files?.[0])}
          />
          {file ? (
            <p className="text-sm"><span className="font-mono">{file.name}</span> · {(file.size / 1024 / 1024).toFixed(1)} MB</p>
          ) : (
            <p className="text-sm text-slate-400">Drop your dashcam clip here (.mp4 or .mov, up to 200 MB and 65 s)</p>
          )}
          <label
            htmlFor="video-file"
            className="mt-3 inline-block cursor-pointer rounded-sm border border-slate-600 px-3 py-1.5 text-sm hover:bg-slate-800 focus-within:ring-2"
          >
            {file ? 'Choose a different file' : 'Choose a file'}
          </label>
          {fileError && <p role="alert" className="mt-3 text-sm text-red-300">{fileError}</p>}
        </div>

        <fieldset disabled={busy} className="space-y-4">
          <label className="block space-y-1">
            <span className="text-sm font-medium">Where did it happen?</span>
            <select className={field} value={location} onChange={(e) => setLocation(e.target.value as CaseMeta['location_type'])}>
              {LOCATIONS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-sm font-medium">Which vehicle is yours?</span>
            <select className={field} value={vehicle} onChange={(e) => setVehicle(e.target.value as 'A' | 'B')}>
              <option value="A">The one with the camera (Vehicle A)</option>
              <option value="B">The other vehicle (Vehicle B)</option>
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-sm font-medium">What happened, in your words?</span>
            <textarea className={field} rows={3} maxLength={2000} value={description} onChange={(e) => setDescription(e.target.value)} />
          </label>
          <div className="grid gap-4 sm:grid-cols-3">
            <label className="block space-y-1">
              <span className="text-sm font-medium">Posted limit (mph) <span className="text-slate-500">optional</span></span>
              <input className={field} type="number" min={5} max={85} value={limit} onChange={(e) => setLimit(e.target.value)} />
            </label>
            <label className="block space-y-1">
              <span className="text-sm font-medium">Weather <span className="text-slate-500">optional</span></span>
              <input className={field} maxLength={40} value={weather} onChange={(e) => setWeather(e.target.value)} />
            </label>
            <label className="block space-y-1">
              <span className="text-sm font-medium">Road surface <span className="text-slate-500">optional</span></span>
              <select className={field} value={surface} onChange={(e) => setSurface(e.target.value as 'dry' | 'wet' | '')}>
                <option value="">Not sure</option>
                <option value="dry">Dry</option>
                <option value="wet">Wet</option>
              </select>
            </label>
          </div>
        </fieldset>

        {busy && (
          <div className="space-y-1">
            <div
              role="progressbar" aria-label="Upload progress" aria-valuemin={0} aria-valuemax={100}
              aria-valuenow={Math.round(progress * 100)} className="h-2 overflow-hidden rounded-sm bg-slate-800"
            >
              <div className="h-full bg-amber-400 transition-[width]" style={{ width: `${progress * 100}%` }} />
            </div>
            <p className="text-xs text-slate-400">{done ? 'Uploaded.' : `Uploading… ${Math.round(progress * 100)}%`}</p>
          </div>
        )}
        {done && (
          <p className="break-all text-xs text-slate-300" role="status">
            Evidence fingerprint (SHA-256): <span className="font-mono">{done.evidence_sha256}</span>
          </p>
        )}
        {error && <p role="alert" className="rounded border border-red-800 bg-red-950/50 p-3 text-sm text-red-200">{error}</p>}

        <button
          type="submit" disabled={!file || busy}
          className="rounded-sm bg-amber-400 px-4 py-2 text-sm font-semibold text-slate-950 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Upload and analyze
        </button>
      </form>
      <RecentCases onOpen={onOpen} />
    </div>
  )
}
