import type { CaseMeta, DisputeRequest, DisputeResponse, Scene, Verdict } from './types'

const BASE = '/api'
const enc = encodeURIComponent

/** FastAPI errors: `detail` is a string, or a list of validation issues. */
async function errorText(res: Response, what: string): Promise<string> {
  let detail = res.statusText
  try {
    const body = (await res.json()) as { detail?: unknown }
    if (typeof body.detail === 'string') detail = body.detail
    else if (Array.isArray(body.detail))
      detail = body.detail.map((d: { msg?: string }) => d.msg ?? 'invalid').join('; ')
  } catch {
    /* non-JSON body: keep statusText */
  }
  return `${res.status} ${detail} — ${what}`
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

export const api = {
  getCase: (id: string) => request<CaseMeta>('GET', `/cases/${enc(id)}`),
  getScene: (id: string) => request<Scene>('GET', `/cases/${enc(id)}/scene`),
  getVerdict: (id: string) => request<Verdict>('GET', `/cases/${enc(id)}/verdict`),
  postDispute: (id: string, body: DisputeRequest) =>
    request<DisputeResponse>('POST', `/cases/${enc(id)}/disputes`, body),
  resetDisputes: (id: string) => request<Verdict>('DELETE', `/cases/${enc(id)}/disputes`),
}
