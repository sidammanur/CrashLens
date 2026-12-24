import type { Correction } from './components/LocationPanel'
import type {
  CalibrationCheck,
  Cr3Codes,
  EvidenceItem,
  EvidenceList,
  PrefillResult,
  Candidates,
  Layout,
  RoadView,
  Calibration, CalibrationRequest, CaseMeta, Detections, DisputeRequest, DisputeResponse, FramesManifest, LightReadings,
  OtherTypeSuggestion, OtherVehiclePick, ReconReport, RenderInfo, Scene, Status, TypeChange, UploadResponse, Verdict, VehicleTypeInfo, VideoInfo,
} from './types'

export const BASE = '/api'
const enc = encodeURIComponent

/** FastAPI errors: `detail` is a string, or a list of validation issues. */
async function errorText(res: Response, what: string): Promise<string> {
  let detail = res.statusText
  try {
    const text = await res.text()
    // the dev server's proxy answers an empty 500 (or a 502-504) when the API behind it isn't running
    if ((res.status === 500 && text === '') || (res.status >= 502 && res.status <= 504)) return `Failed to fetch (${what})`
    const body = JSON.parse(text) as { detail?: unknown }
    if (typeof body.detail === 'string') detail = body.detail
    else if (Array.isArray(body.detail))
      detail = body.detail.map((d: { msg?: string }) => d.msg ?? 'invalid').join('; ')
  } catch {
    /* non-JSON body: keep statusText */
  }
  return `${res.status} ${detail} (${what})`
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!res.ok) throw new Error(await errorText(res, `${method} ${path}`))
  return (await res.json()) as T
}

export interface UploadFields {
  location_type: CaseMeta['location_type']
  user_vehicle: 'A' | 'B'
  description: string
  posted_limit_mph?: string
  weather?: string
  surface?: 'dry' | 'wet' | ''
  vehicle_type?: CaseMeta['vehicle_type']
  camera_facing?: 'front' | 'rear'
  camera_type?: 'dashcam' | 'phone' | 'other'
  camera_car_involved?: 'yes' | 'no'
}

type UploadBody = { detail?: unknown } & Partial<UploadResponse>

function parseBody(text: string): UploadBody | null {
  try {
    return JSON.parse(text) as UploadBody
  } catch {
    return null
  }
}

/** multipart upload via XHR (fetch has no upload progress). Resolves with the 201 body. */
export function uploadCase(
  file: File,
  fields: UploadFields,
  onProgress: (fraction: number) => void,
): Promise<UploadResponse> {
  return new Promise((resolve, reject) => {
    const form = new FormData()
    form.append('video', file)
    for (const [k, v] of Object.entries(fields)) if (v !== undefined && v !== '') form.append(k, v)
    const xhr = new XMLHttpRequest()
    xhr.open('POST', `${BASE}/cases`)
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress(e.loaded / e.total)
    }
    xhr.onerror = () => reject(new Error('Network error: is the API running on :8000?'))
    xhr.onload = () => {
      const body = parseBody(xhr.responseText)
      if (xhr.status === 201 && body) return resolve(body as UploadResponse)
      const detail = body?.detail
      const msg = typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d: { msg?: string }) => d.msg ?? 'invalid').join('; ')
          : xhr.statusText
      reject(new Error(`${xhr.status} ${msg}`))
    }
    xhr.send(form)
  })
}

/** Multipart POST (evidence upload): JSON response, errors as text. */
async function postForm<T>(path: string, form: FormData): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { method: 'POST', body: form })
  if (!res.ok) throw new Error(await errorText(res, `POST ${path}`))
  return (await res.json()) as T
}

export const evidenceUrl = (caseId: string, itemId: string, preview = false) =>
  `${BASE}/cases/${enc(caseId)}/evidence/${enc(itemId)}/${preview ? 'preview' : 'file'}`
export const exportUrl = (caseId: string, includePersonal: boolean) =>
  `${BASE}/cases/${enc(caseId)}/export${includePersonal ? '?include_personal=true' : ''}`

export const api = {
  listEvidence: (id: string) => request<EvidenceList>('GET', `/cases/${enc(id)}/evidence`),
  addEvidence: (id: string, form: FormData) => postForm<EvidenceItem>(`/cases/${enc(id)}/evidence`, form),
  deleteEvidence: (id: string, item: string) =>
    request<{ deleted: string }>('DELETE', `/cases/${enc(id)}/evidence/${enc(item)}?confirm=true`),
  annotateEvidence: (id: string, item: string, body: unknown) =>
    request<EvidenceItem>('PUT', `/cases/${enc(id)}/evidence/${enc(item)}/annotation`, body),
  prefillEvidence: (id: string, item: string) =>
    request<PrefillResult>('POST', `/cases/${enc(id)}/evidence/${enc(item)}/prefill`),
  setCrashTime: (id: string, crashTime: string | null) =>
    request<{ crash_time: EvidenceList['crash_time'] }>('PUT', `/cases/${enc(id)}/evidence-crash-time`, { crash_time: crashTime }),
  cr3Codes: () => request<Cr3Codes>('GET', '/evidence/cr3-codes'),
  vehicleTypes: () => request<VehicleTypeInfo[]>('GET', '/vehicle-types'),
  listCases: () => request<CaseMeta[]>('GET', '/cases'),
  getStatus: (id: string) => request<Status>('GET', `/cases/${enc(id)}/status`),
  getVideoInfo: (id: string) => request<VideoInfo>('GET', `/cases/${enc(id)}/video-info`),
  getFramesInfo: (id: string) => request<FramesManifest>('GET', `/cases/${enc(id)}/frames-info`),
  reingest: (id: string) => request<Status>('POST', `/cases/${enc(id)}/reingest`),
  postImpact: (id: string, t: number, roadView?: RoadView | null) =>
    request<Status>('POST', `/cases/${enc(id)}/impact`, roadView ? { t, road_view: roadView } : { t }),
  getLayout: (id: string) => request<Layout>('GET', `/cases/${enc(id)}/layout`),
  getCandidates: (id: string) => request<Candidates>('GET', `/cases/${enc(id)}/candidates`),
  postVehicleTypes: (id: string, body: { vehicle_type?: string; other_type?: string }) =>
    request<Status>('POST', `/cases/${enc(id)}/vehicle-types`, body),
  getTypeChange: (id: string) => request<TypeChange>('GET', `/cases/${enc(id)}/type-change`),
  postLanes: (id: string, lanes_per_dir: number) => request<Status>('POST', `/cases/${enc(id)}/lanes`, { lanes_per_dir }),
  postLocation: (id: string, location_type: string) => request<Status>('POST', `/cases/${enc(id)}/location`, { location_type }),
  getCorrections: (id: string) => request<{ corrections: Correction[]; stage: string | null }>('GET', `/cases/${enc(id)}/corrections`),
  getOtherType: (id: string, p: OtherVehiclePick) =>
    request<OtherTypeSuggestion>('GET', `/cases/${enc(id)}/other-type?frame=${p.frame}&u=${p.u}&v=${p.v}`),

  getCase: (id: string) => request<CaseMeta>('GET', `/cases/${enc(id)}`),
  getScene: (id: string) => request<Scene>('GET', `/cases/${enc(id)}/scene`),
  getVerdict: (id: string) => request<Verdict>('GET', `/cases/${enc(id)}/verdict`),
  postDispute: (id: string, body: DisputeRequest) =>
    request<DisputeResponse>('POST', `/cases/${enc(id)}/disputes`, body),
  resetDisputes: (id: string) => request<Verdict>('DELETE', `/cases/${enc(id)}/disputes`),

  getDetections: (id: string) => request<Detections>('GET', `/cases/${enc(id)}/detections`),
  getCalibration: (id: string) => request<Calibration | null>('GET', `/cases/${enc(id)}/calibration`), // null: none yet
  postCalibration: (id: string, body: CalibrationRequest) =>
    request<Status>('POST', `/cases/${enc(id)}/calibration`, body),
  getRecon: (id: string) => request<ReconReport | null>('GET', `/cases/${enc(id)}/recon`), // null: no report
  checkCalibration: (id: string, body: CalibrationRequest) =>
    request<CalibrationCheck>('POST', `/cases/${enc(id)}/calibration/check`, body),
  getLights: (id: string) => request<LightReadings>('GET', `/cases/${enc(id)}/lights`),
  getRender: (id: string) => request<RenderInfo>('GET', `/cases/${enc(id)}/render`),
  postRender: (id: string, view: 'chase' | 'aerial' = 'chase') =>
    request<RenderInfo>('POST', `/cases/${enc(id)}/render?view=${view}`),
}
