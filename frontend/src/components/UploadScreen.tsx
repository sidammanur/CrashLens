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

const field = 'road-small h-10 w-full rounded-road border border-road-line bg-white px-3 focus:border-road-ink focus:outline-none focus-visible:outline-[3px] focus-visible:outline-road-yellow'
const area = 'road-small w-full rounded-road border border-road-line bg-white px-3 py-2 focus:border-road-ink focus:outline-none focus-visible:outline-[3px] focus-visible:outline-road-yellow'
const GROUPS = ['About the crash', 'The camera car', 'Last details'] as const

/** One group of two or three questions (a fieldset, so screen readers announce it); only the current one shows. */
function Group({ k, at, busy, children }: { k: number; at: number; busy: boolean; children: ReactNode }) {
  return (
    <fieldset disabled={busy} hidden={k !== at} aria-label={`Questions ${k + 1} of ${GROUPS.length}: ${GROUPS[k]}`} className="space-y-4">
      <legend className="road-title mb-4">{GROUPS[k]}</legend>
      {children}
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
  const [at, setAt] = useState(0) // which group of questions shows, once a video is chosen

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
  const label = 'road-label block space-y-1'
  const help = 'road-small block text-road-ink2'
  return (
    <div className="space-y-8 font-road text-road-ink">
      <form onSubmit={submit} className="space-y-6" aria-label="Upload dashcam video">
        {/* Step 1: the drop area and nothing else */}
        <div hidden={!!file}
          onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`rounded-road border-2 border-dashed px-6 py-16 text-center ${dragging ? 'border-road-ink bg-white' : 'border-road-line bg-white'}`}
        >
          <input
            ref={picker} id="video-file" type="file" accept={ACCEPT} className="sr-only" disabled={busy}
            onChange={(e) => choose(e.target.files?.[0])}
          />
          <p className="road-title">Drop your dashcam video here</p>
          <p className="road-small mt-1 text-road-ink2">.mp4 or .mov, up to 2 GB and 30 minutes. A long recording is cropped to the crash automatically.</p>
          <label htmlFor="video-file"
                 className="road-label mt-6 inline-flex h-11 cursor-pointer items-center rounded-road bg-road-yellow px-5 text-road-ink focus-within:outline focus-within:outline-[3px] focus-within:outline-road-yellow">
            Choose a file
          </label>
          {fileError && <p role="alert" className="road-small mt-3 text-red-300">{fileError}</p>}
        </div>

        {file && (
          <p className="road-small text-road-ink2">
            <span className="road-value text-road-ink">{file.name}</span>, {(file.size / 1024 / 1024).toFixed(1)} MB.{' '}
            <label htmlFor="video-file" className="cursor-pointer text-road-ink underline underline-offset-4">Choose a different file</label>
          </p>
        )}

        <div hidden={!file} className="space-y-6 rounded-road border border-road-line bg-white p-6">
          <p className="road-small text-road-ink2">Every answer is filled in already; change any that are wrong.</p>
          <Group k={0} at={at} busy={busy}>
            <label className={label}>
              <span>Where did it happen?</span>
              <select className={field} value={location} onChange={(e) => setLocation(e.target.value as CaseMeta['location_type'])}>
                {LOCATIONS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
              </select>
            </label>
            <label className={label}>
              <span>Which vehicle is yours?</span>
              <select className={field} value={vehicle} onChange={(e) => setVehicle(e.target.value as 'A' | 'B')}>
                <option value="A">The one with the camera (Vehicle A)</option>
                <option value="B">The other vehicle (Vehicle B)</option>
              </select>
            </label>
            <label className={label}>
              <span>What happened, in your words? <span className="font-normal text-road-ink2">Optional</span></span>
              <textarea className={area} rows={3} maxLength={2000} value={description} onChange={(e) => setDescription(e.target.value)} />
            </label>
          </Group>
          <Group k={1} at={at} busy={busy}>
            <label className={label}>
              <span>What is the vehicle with the camera?</span>
              <select className={field} value={vehicleType} aria-label="Camera vehicle type" onChange={(e) => setVehicleType(e.target.value)}>
                {types.length === 0 && <option value="compact_sedan">Compact / sedan</option>}
                {types.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
              </select>
              <span className={help}>Sets its size and how high the camera can be (up to about 13 ft in a truck cab).</span>
            </label>
            <label className={label}>
              <span>What recorded the video?</span>
              <select className={field} value={cameraType} onChange={(e) => setCameraType(e.target.value as 'dashcam' | 'phone' | 'other')}>
                <option value="dashcam">A dashcam</option>
                <option value="phone">A phone</option>
                <option value="other">Something else, or not sure</option>
              </select>
              <span className={help}>Sets how wide the lens is assumed to be when the road gives no way to measure it.</span>
            </label>
            <label className={label}>
              <span>Which way does the camera face?</span>
              <select className={field} value={facing} onChange={(e) => setFacing(e.target.value as 'front' | 'rear')}>
                <option value="front">Forward, through the windshield</option>
                <option value="rear">Backward, through the rear window (not supported yet)</option>
              </select>
            </label>
          </Group>
          <Group k={2} at={at} busy={busy}>
            <label className={label}>
              <span>Was the camera car involved in the crash?</span>
              <select className={field} value={involved} onChange={(e) => setInvolved(e.target.value as 'yes' | 'no')}>
                <option value="yes">Yes</option>
                <option value="no">No, it only filmed it (not supported yet)</option>
              </select>
            </label>
            <details className="road-small">
              <summary className="road-label cursor-pointer">Speed limit, weather and road surface (optional)</summary>
              <div className="mt-4 grid gap-4 sm:grid-cols-3">
                <label className={label}>
                  <span>Posted limit (mph)</span>
                  <input className={field} type="number" min={5} max={85} value={limit} onChange={(e) => setLimit(e.target.value)} />
                </label>
                <label className={label}>
                  <span>Weather</span>
                  <input className={field} maxLength={40} value={weather} onChange={(e) => setWeather(e.target.value)} />
                </label>
                <label className={label}>
                  <span>Road surface</span>
                  <select className={field} value={surface} onChange={(e) => setSurface(e.target.value as 'dry' | 'wet' | '')}>
                    <option value="">Not sure</option>
                    <option value="dry">Dry</option>
                    <option value="wet">Wet</option>
                  </select>
                </label>
              </div>
            </details>
          </Group>

          {busy && (
            <div className="space-y-1">
              <div role="progressbar" aria-label="Upload progress" aria-valuemin={0} aria-valuemax={100}
                   aria-valuenow={Math.round(progress * 100)} className="h-2 overflow-hidden rounded-road bg-road-line">
                <div className="h-full bg-road-ink" style={{ width: `${progress * 100}%` }} />
              </div>
              <p className="road-small text-road-ink2">{done ? 'Uploaded.' : `Uploading… ${Math.round(progress * 100)}%`}</p>
            </div>
          )}
          {done && (
            <p className="road-small break-all text-road-ink2" role="status">
              Evidence fingerprint (SHA-256): <span className="road-value">{done.evidence_sha256}</span>
            </p>
          )}
          {error && <p role="alert" className="road-small rounded-road border border-red-800 bg-red-950/50 p-3 text-red-200">{error}</p>}

          <div className="flex flex-wrap items-center gap-3">
            <button type="submit" disabled={!file || busy}
                    className="road-label h-11 rounded-road bg-road-yellow px-5 text-road-ink focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-road-yellow disabled:cursor-not-allowed disabled:bg-road-line disabled:text-road-ink2">
              Upload and analyze
            </button>
            {at < GROUPS.length - 1 && (
              <button type="button" onClick={() => setAt(at + 1)} disabled={busy}
                      className="road-label road-focus h-11 rounded-road border border-road-ink px-4 text-road-ink">
                More questions
              </button>
            )}
            {at > 0 && (
              <button type="button" onClick={() => setAt(at - 1)} disabled={busy} className="road-small road-focus px-2 text-road-ink2 underline underline-offset-4">
                Back
              </button>
            )}
          </div>
        </div>
      </form>
      <RecentCases onOpen={onOpen} />
    </div>
  )
}
