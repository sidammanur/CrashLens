import { useEffect, useRef, useState, type FormEvent } from 'react'
import { api, uploadCase, type UploadFields } from '../../api'
import { asset } from '../../lib/asset'
import { LOCATION_LABEL } from '../../lib/format'
import { shortResult } from '../../lib/headline'
import { myUploads, rememberName, rememberUpload, uploadName } from '../../lib/myCases'
import { plainError } from '../../lib/plain'
import { rememberCase } from '../../lib/route'
import { ACCEPT, validateFile } from '../../lib/upload'
import { useVehicleTypes } from '../../lib/vehicleTypes'
import type { CaseMeta } from '../../types'
import { StepBar } from './StepBar'

const field = 'min-h-[44px] w-full rounded border border-line2 bg-page px-3 text-[15px] text-ink focus:border-accent focus:outline-none'
const label = 'block space-y-1.5 text-[15px] text-ink2'

/** The samples' names on this screen, as the mockup gives them (docs/redesign/kit/mockup/local-home.html). */
const SHORT: Record<string, string> = { 'left-turn': 'Left turn', 'red-light': 'Red light', 'rear-end': 'Rear-end', 'lane-change': 'Lane change' }

interface Clip { id: string; name: string; date: string; thumb: string; result: string }
interface SampleCard { slug: string; title: string; result: string; poster: string }

/** Your earlier clips (this browser's uploads still on this computer), newest first, with their results. */
function useClips(): { clips: Clip[]; down: string | null } {
  const [clips, setClips] = useState<Clip[]>([])
  const [down, setDown] = useState<string | null>(null)
  useEffect(() => {
    const mine = new Set(myUploads())
    let alive = true
    api.listCases().then(async (cases) => {
      const own = cases.filter((c) => mine.has(c.case_id)).sort((a, b) => b.received_at.localeCompare(a.received_at))
      const rows = await Promise.all(own.map(async (c) => {
        const v = await api.getVerdict(c.case_id).catch(() => null)
        return { id: c.case_id, name: uploadName(c.case_id) ?? 'Clip', date: new Date(c.received_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' }),
                 thumb: `/api/cases/${encodeURIComponent(c.case_id)}/thumbs/0`, result: v ? shortResult(v.split, v.split_range) : 'Not finished' }
      }))
      if (alive) setClips(rows)
    }).catch((e: unknown) => { if (alive) setDown(plainError(e)) }) // the API isn't answering: say how to start it
    return () => { alive = false }
  }, [])
  return { clips, down }
}

/** The samples to try, with their results read from the data. */
function useSamples(): SampleCard[] {
  const [cards, setCards] = useState<SampleCard[]>([])
  useEffect(() => {
    let alive = true
    fetch(asset('/samples/index.json')).then((r) => r.json()).then(async (d: { samples: { slug: string; title: string; kind: string; error?: { b_rel_m: number; t: number } | null }[] }) => {
      // this computer shows every sample (the public site keeps only those with B within 1 m: onSite)
      const shown = d.samples
      const rows = await Promise.all(shown.map(async (s) => {
        const v = await fetch(asset(`/samples/${s.slug}/verdict.json`)).then((r) => r.json()).catch(() => null)
        return { slug: s.slug, title: SHORT[s.slug] ?? s.title, result: v ? shortResult(v.split, v.split_range) : '', poster: asset(`/samples/${s.slug}/poster.jpg`) }
      }))
      if (alive) setCards(rows)
    }).catch(() => undefined)
    return () => { alive = false }
  }, [])
  return cards
}

/** The Clip step: the file, three questions already answered, everything else under More details, then Start. */
function ClipForm({ file, onCancel, onUploaded }: { file: File; onCancel: () => void; onUploaded: (id: string) => void }) {
  const types = useVehicleTypes()
  const [location, setLocation] = useState<CaseMeta['location_type']>('intersection_signal')
  const [vehicle, setVehicle] = useState<'A' | 'B'>('A')
  const [vehicleType, setVehicleType] = useState('compact_sedan')
  const [facing, setFacing] = useState<'front' | 'rear'>('front')
  const [cameraType, setCameraType] = useState<'dashcam' | 'phone' | 'other'>('dashcam')
  const [involved, setInvolved] = useState<'yes' | 'no'>('yes')
  const [description, setDescription] = useState('')
  const [limit, setLimit] = useState('')
  const [weather, setWeather] = useState('')
  const [surface, setSurface] = useState<'dry' | 'wet' | ''>('')
  const [progress, setProgress] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const refused = facing === 'rear' ? "Rear-facing cameras don't work yet." : involved === 'no' ? 'It only works when the camera car was in the crash.' : null
  const busy = progress !== null
  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (busy || refused) return
    setError(null)
    setProgress(0)
    const fields: UploadFields = { location_type: location, user_vehicle: vehicle, description, posted_limit_mph: limit, weather, surface,
                                   vehicle_type: vehicleType, camera_facing: facing, camera_type: cameraType, camera_car_involved: involved }
    try {
      const res = await uploadCase(file, fields, setProgress)
      rememberUpload(res.case_id)
      rememberName(res.case_id, file.name)
      rememberCase(res.case_id)
      onUploaded(res.case_id)
    } catch (err) {
      setError(plainError(err))
      setProgress(null)
    }
  }
  return (
    <form onSubmit={submit} aria-label="Upload dashcam video" className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1fr)_380px]">
      <div>
        <p className="font-mono text-[15px] text-ink">{file.name}</p>
        <p className="mt-1 text-[15px] text-ink2">{(file.size / 1024 / 1024).toFixed(1)} MB. It stays on this computer.</p>
        <button type="button" onClick={onCancel} disabled={busy} className="mt-2 min-h-[44px] text-[15px] text-ink2 underline underline-offset-4 hover:text-white">Pick a different clip</button>
      </div>
      <fieldset disabled={busy} className="space-y-5">
        <legend className="sr-only">About the clip</legend>
        <label className={label}><span>Where was it?</span>
          <select className={field} value={location} onChange={(e) => setLocation(e.target.value as CaseMeta['location_type'])}>
            {Object.entries(LOCATION_LABEL).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </label>
        <label className={label}><span>Which car is yours?</span>
          <select className={field} value={vehicle} onChange={(e) => setVehicle(e.target.value as 'A' | 'B')}>
            <option value="A">The one with the camera</option>
            <option value="B">The other one</option>
          </select>
        </label>
        <label className={label}><span>What kind of car has the camera?</span>
          <select className={field} value={vehicleType} aria-label="Camera vehicle type" onChange={(e) => setVehicleType(e.target.value)}>
            {types.length === 0 && <option value="compact_sedan">Compact / sedan</option>}
            {types.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
          </select>
        </label>
        <details className="acc">
          <summary>More details</summary>
          <div className="space-y-5 pb-5">
            <label className={label}><span>What recorded it?</span>
              <select className={field} value={cameraType} onChange={(e) => setCameraType(e.target.value as 'dashcam' | 'phone' | 'other')}>
                <option value="dashcam">A dashcam</option><option value="phone">A phone</option><option value="other">Something else, or not sure</option>
              </select>
            </label>
            <label className={label}><span>Which way does the camera face?</span>
              <select className={field} value={facing} onChange={(e) => setFacing(e.target.value as 'front' | 'rear')}>
                <option value="front">Forward, through the windshield</option><option value="rear">Backward, through the rear window</option>
              </select>
            </label>
            <label className={label}><span>Was the camera car in the crash?</span>
              <select className={field} value={involved} onChange={(e) => setInvolved(e.target.value as 'yes' | 'no')}>
                <option value="yes">Yes</option><option value="no">No, it only filmed it</option>
              </select>
            </label>
            <label className={label}><span>What happened, in your words?</span>
              <textarea className={`${field} py-2`} rows={3} maxLength={2000} value={description} onChange={(e) => setDescription(e.target.value)} />
            </label>
            <label className={label}><span>Posted limit (mph)</span>
              <input className={field} type="number" min={5} max={85} value={limit} onChange={(e) => setLimit(e.target.value)} />
            </label>
            <label className={label}><span>Weather</span>
              <input className={field} maxLength={40} value={weather} onChange={(e) => setWeather(e.target.value)} />
            </label>
            <label className={label}><span>Road surface</span>
              <select className={field} value={surface} onChange={(e) => setSurface(e.target.value as 'dry' | 'wet' | '')}>
                <option value="">Not sure</option><option value="dry">Dry</option><option value="wet">Wet</option>
              </select>
            </label>
          </div>
        </details>
        {refused && <p role="alert" className="text-[15px] text-accent-text">{refused}</p>}
        {error && <p role="alert" className="text-[15px] text-bad">{error}</p>}
        {busy && (
          <div role="progressbar" aria-label="Upload progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round((progress ?? 0) * 100)}>
            <StepBar current={0} progress={progress ?? 0} />
          </div>
        )}
        <button type="submit" disabled={busy || !!refused}
                className="min-h-[44px] rounded bg-ink px-5 text-[15px] font-medium text-page hover:bg-white disabled:bg-line2 disabled:text-ink3">
          {busy ? `Uploading, ${Math.round((progress ?? 0) * 100)}%` : 'Start'}
        </button>
      </fieldset>
    </form>
  )
}

/** What localhost opens on: drop a clip (anywhere on the page), your clips, and samples to try. */
export function LocalHome({ initialFile = null, onUploaded, onOpen }: { initialFile?: File | null; onUploaded: (id: string) => void; onOpen: (id: string) => void }) {
  const [file, setFile] = useState<File | null>(() => (initialFile && !validateFile(initialFile) ? initialFile : null))
  const [fileError, setFileError] = useState<string | null>(() => (initialFile ? validateFile(initialFile) : null))
  const [over, setOver] = useState(false)
  const picker = useRef<HTMLInputElement>(null)
  const { clips, down } = useClips()
  const samples = useSamples()
  const choose = (f: File | undefined) => {
    if (!f) return
    const problem = validateFile(f)
    setFileError(problem)
    setFile(problem ? null : f)
  }
  useEffect(() => { // dropping anywhere on the page works
    const dragover = (e: DragEvent) => { if (e.dataTransfer?.types.includes('Files')) { e.preventDefault(); setOver(true) } }
    const leave = (e: DragEvent) => { if (e.relatedTarget === null) setOver(false) }
    const drop = (e: DragEvent) => { setOver(false); const f = e.dataTransfer?.files?.[0]; if (f) { e.preventDefault(); choose(f) } }
    window.addEventListener('dragover', dragover)
    window.addEventListener('dragleave', leave)
    window.addEventListener('drop', drop)
    return () => { window.removeEventListener('dragover', dragover); window.removeEventListener('dragleave', leave); window.removeEventListener('drop', drop) }
  }, [])
  if (file) return <main className="mx-auto max-w-[1240px] px-5 pb-24"><StepBar current={0} /><ClipForm file={file} onCancel={() => setFile(null)} onUploaded={onUploaded} /></main>
  const dashes = 'repeating-linear-gradient(90deg,#6E5524 0 30px,transparent 30px 60px)'
  return (
    <main className="mx-auto max-w-[1240px] px-5 pb-24">
      {down && <p role="alert" className="mb-6 text-[17px] text-bad">{down}</p>}
      <section aria-label="Drop a clip" className={`relative mt-6 bg-panel ${over ? 'outline outline-2 outline-accent' : ''}`}
               style={{ backgroundImage: `${dashes}, ${dashes}`, backgroundPosition: '0 0, 0 100%', backgroundSize: '100% 2px, 100% 2px', backgroundRepeat: 'no-repeat' }}>
        <div className="flex min-h-[420px] flex-col items-center justify-center px-6 py-16 text-center">
          <h1 className="font-serif text-[clamp(44px,6vw,80px)] font-[350] leading-none tracking-[-0.03em] text-ink">Drop a <span className="text-accent">clip</span> here</h1>
          <input ref={picker} id="video-file" type="file" accept={ACCEPT} className="sr-only" tabIndex={-1} aria-hidden="true" onChange={(e) => choose(e.target.files?.[0])} />
          <button type="button" onClick={() => picker.current?.click()} className="mt-8 min-h-[44px] rounded bg-ink px-5 text-[15px] font-medium text-page hover:bg-white">Pick a file</button>
          <p className="mt-5 text-[15px] text-ink2">mp4 or mov, up to 2 GB. It stays on this computer.</p>
          {fileError && <p role="alert" className="mt-3 text-[15px] text-bad">{fileError}</p>}
        </div>
      </section>
      {clips.length > 0 && (
        <section aria-label="Your clips" className="mt-16">
          <h2 className="font-serif text-[30px] font-normal tracking-[-0.02em]">Your clips</h2>
          <ul className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {clips.map((c) => (
              <li key={c.id}>
                <button type="button" onClick={() => onOpen(c.id)} className="block w-full text-left">
                  <img src={c.thumb} alt="" className="aspect-video w-full bg-panel object-cover grayscale" />
                  <span className="mt-3 block truncate text-[15px] font-medium text-ink">{c.name}</span>
                  <span className="block text-[14px] text-ink2">{c.date}, {c.result}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
      {samples.length > 0 && (
        <section aria-label="Samples" className="mt-16">
          <h2 className="font-serif text-[30px] font-normal tracking-[-0.02em]">No clip? Use one of these</h2>
          <ul className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {samples.map((s) => (
              <li key={s.slug}>
                <button type="button" onClick={() => { rememberCase(`sample-${s.slug}`); onOpen(`sample-${s.slug}`) }} className="block w-full text-left">
                  <img src={s.poster} alt="" className="aspect-video w-full bg-panel object-cover grayscale" />
                  <span className="mt-3 block text-[15px] font-medium text-ink">{s.title}</span>
                  <span className="block text-[14px] text-ink2">{s.result}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  )
}
