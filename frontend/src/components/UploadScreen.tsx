import { useRef, useState, type DragEvent, type FormEvent, type ReactNode } from 'react'
import { uploadCase, type UploadFields } from '../api'
import { ACCEPT, validateFile } from '../lib/upload'
import { useVehicleTypes } from '../lib/vehicleTypes'
import type { CaseMeta, UploadResponse } from '../types'
import { RecentCases } from './RecentCases'
import { rememberUpload } from '../lib/myCases'
import { plainError } from '../lib/plain'
import { LOCATION_LABEL } from '../lib/format'

const LOCATIONS = Object.entries(LOCATION_LABEL).map(([value, label]) => ({ value: value as CaseMeta['location_type'], label }))

const field = 'h-10 w-full rounded border border-slate-700 bg-slate-900 px-3 text-sm focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent-soft'
const area = 'w-full rounded border border-slate-700 bg-slate-900 px-3 py-2 text-sm focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent-soft'
const card = 'space-y-4 rounded-lg border border-slate-800 bg-slate-900 p-6 shadow-hair'

/** A numbered step of the upload form (a fieldset: screen readers announce "Step n of 3"). */
function Step({ n, title, busy, children }: { n: number; title: string; busy: boolean; children: ReactNode }) {
  return (
    <fieldset disabled={busy} aria-label={`Step ${n} of 3: ${title}`} className={card}>
      <legend className="float-left mb-6 w-full">
        <span className="eyebrow block text-accent">0{n} · {title}</span>
      </legend>
      <div className="clear-both space-y-4">{children}</div>
    </fieldset>
  )
}

interface Props {
  onUploaded: (id: string) => void
  onOpen: (id: string) => void
  /** A file already chosen elsewhere (the top bar's button, or dropped on a case page). */
  initialFile?: File | null
}

export function UploadScreen({ onUploaded, onOpen, initialFile = null }: Props) {
  const [file, setFile] = useState<File | null>(() => (initialFile && !validateFile(initialFile) ? initialFile : null))
  const [fileError, setFileError] = useState<string | null>(() => (initialFile ? validateFile(initialFile) : null))
  const [dragging, setDragging] = useState(false)
  const [location, setLocation] = useState<CaseMeta['location_type']>('intersection_signal')
  const [vehicle, setVehicle] = useState<'A' | 'B'>('A')
  const [vehicleType, setVehicleType] = useState<string>('compact_sedan')
  const types = useVehicleTypes()
  const [facing, setFacing] = useState<'front' | 'rear'>('front')
  const [cameraType, setCameraType] = useState<'dashcam' | 'phone' | 'other'>('dashcam')
  const [involved, setInvolved] = useState<'yes' | 'no'>('yes')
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
    const fields: UploadFields = { location_type: location, user_vehicle: vehicle, description, posted_limit_mph: limit, weather, surface,
                                   vehicle_type: vehicleType, camera_facing: facing, camera_type: cameraType, camera_car_involved: involved }
    try {
      const res = await uploadCase(file, fields, setProgress)
      setDone(res)
      rememberUpload(res.case_id) // listed later under Earlier cases, in this browser only
      setTimeout(() => onUploaded(res.case_id), 1200) // let the user see the hash first
    } catch (err) {
      setError(plainError(err))
      setProgress(null)
    }
  }

  const busy = progress !== null
  return (
    <div className="space-y-8">
      <form onSubmit={submit} className="space-y-6" aria-label="Upload dashcam video">
        <Step n={1} title="Video" busy={busy}>
        <div
          onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`rounded-lg border-2 border-dashed p-8 text-center ${dragging ? 'border-accent bg-accent-soft' : 'border-slate-700 bg-slate-950'}`}
        >
          <input
            ref={picker} id="video-file" type="file" accept={ACCEPT} className="sr-only" disabled={busy}
            onChange={(e) => choose(e.target.files?.[0])}
          />
          {file ? (
            <p className="text-sm"><span className="font-mono">{file.name}</span> · {(file.size / 1024 / 1024).toFixed(1)} MB</p>
          ) : (
            <>
              <p className="text-lg font-semibold">Drop your dashcam video here</p>
              <p className="mt-1 text-sm text-slate-400">.mp4 or .mov, up to 2 GB and 30 minutes. A long recording is cropped to the crash automatically.</p>
            </>
          )}
          <label
            htmlFor="video-file"
            className="mt-4 inline-flex h-10 cursor-pointer items-center rounded border border-slate-700 bg-slate-900 px-4 text-sm font-semibold text-slate-100 shadow-hair hover:bg-slate-950 focus-within:ring-2 focus-within:ring-accent"
          >
            {file ? 'Choose a different file' : 'Choose a file'}
          </label>
          {fileError && <p role="alert" className="mt-3 text-sm text-red-300">{fileError}</p>}
        </div>
        </Step>

        <Step n={2} title="About the crash" busy={busy}>
          <label className="block space-y-1">
            <span className="text-sm font-medium">Where did it happen?</span>
            <select className={field} value={location} onChange={(e) => setLocation(e.target.value as CaseMeta['location_type'])}>
              {LOCATIONS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-sm font-medium">What happened, in your words?</span>
            <textarea className={area} rows={3} maxLength={2000} value={description} onChange={(e) => setDescription(e.target.value)} />
          </label>
          <div className="grid gap-4 sm:grid-cols-3">
            <label className="block space-y-1">
              <span className="text-sm font-medium">Posted limit (mph) <span className="font-normal text-slate-500">optional</span></span>
              <input className={field} type="number" min={5} max={85} value={limit} onChange={(e) => setLimit(e.target.value)} />
            </label>
            <label className="block space-y-1">
              <span className="text-sm font-medium">Weather <span className="font-normal text-slate-500">optional</span></span>
              <input className={field} maxLength={40} value={weather} onChange={(e) => setWeather(e.target.value)} />
            </label>
            <label className="block space-y-1">
              <span className="text-sm font-medium">Road surface <span className="font-normal text-slate-500">optional</span></span>
              <select className={field} value={surface} onChange={(e) => setSurface(e.target.value as 'dry' | 'wet' | '')}>
                <option value="">Not sure</option>
                <option value="dry">Dry</option>
                <option value="wet">Wet</option>
              </select>
            </label>
          </div>
        </Step>

        <Step n={3} title="The camera car" busy={busy}>
          <label className="block space-y-1">
            <span className="text-sm font-medium">Which vehicle is yours?</span>
            <select className={field} value={vehicle} onChange={(e) => setVehicle(e.target.value as 'A' | 'B')}>
              <option value="A">The one with the camera (Vehicle A)</option>
              <option value="B">The other vehicle (Vehicle B)</option>
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-sm font-medium">What is the vehicle with the camera?</span>
            <select className={field} value={vehicleType} aria-label="Camera vehicle type"
                    onChange={(e) => setVehicleType(e.target.value)}>
              {types.length === 0 && <option value="compact_sedan">Compact / sedan</option>}
              {types.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
            </select>
            <span className="block text-xs text-slate-500">Sets its size and how high the camera can be (up to about 4 m in a truck cab).</span>
          </label>
          <label className="block space-y-1">
            <span className="text-sm font-medium">What recorded the video?</span>
            <select className={field} value={cameraType} onChange={(e) => setCameraType(e.target.value as 'dashcam' | 'phone' | 'other')}>
              <option value="dashcam">A dashcam</option>
              <option value="phone">A phone</option>
              <option value="other">Something else, or not sure</option>
            </select>
            <span className="block text-xs text-slate-500">Sets how wide the lens is assumed to be when the road gives no way to measure it.</span>
          </label>
          <label className="block space-y-1">
            <span className="text-sm font-medium">Which way does the camera face?</span>
            <select className={field} value={facing} onChange={(e) => setFacing(e.target.value as 'front' | 'rear')}>
              <option value="front">Forward, through the windshield</option>
              <option value="rear">Backward, through the rear window (not supported yet)</option>
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-sm font-medium">Was the camera car involved in the crash?</span>
            <select className={field} value={involved} onChange={(e) => setInvolved(e.target.value as 'yes' | 'no')}>
              <option value="yes">Yes</option>
              <option value="no">No, it only filmed it (not supported yet)</option>
            </select>
          </label>
        </Step>

        {busy && (
          <div className="space-y-1">
            <div
              role="progressbar" aria-label="Upload progress" aria-valuemin={0} aria-valuemax={100}
              aria-valuenow={Math.round(progress * 100)} className="h-2 overflow-hidden rounded-full bg-slate-800"
            >
              <div className="h-full bg-accent" style={{ width: `${progress * 100}%` }} />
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
          className="h-12 rounded bg-accent px-6 text-base font-semibold text-white hover:bg-accent-hover focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-300"
        >
          Upload and analyze
        </button>
      </form>
      <RecentCases onOpen={onOpen} />
    </div>
  )
}
