/** The cases uploaded from this browser (localStorage), newest last. "Earlier cases" lists only these: a visitor never
 * sees other runs in the local data folder (other browsers, evals, tests, benchmarks), and a public build has none. */
const KEY = 'crashlens.myCases'

export function myUploads(): string[] {
  try {
    const raw = window.localStorage.getItem(KEY)
    const ids = raw ? (JSON.parse(raw) as unknown) : []
    return Array.isArray(ids) ? ids.filter((x): x is string => typeof x === 'string') : []
  } catch {
    return []
  }
}

export function rememberUpload(id: string): void {
  try {
    const ids = myUploads().filter((x) => x !== id)
    window.localStorage.setItem(KEY, JSON.stringify([...ids, id].slice(-200)))
  } catch {
    /* storage unavailable: the case just won't be listed later */
  }
}

const NAMES = 'crashlens.myCaseNames'

/** The file name a case was uploaded from (kept in this browser only; the backend never stores it). */
export function rememberName(id: string, name: string): void {
  try {
    const all = JSON.parse(window.localStorage.getItem(NAMES) ?? '{}') as Record<string, string>
    all[id] = name
    window.localStorage.setItem(NAMES, JSON.stringify(all))
  } catch { /* storage unavailable */ }
}

export function uploadName(id: string): string | null {
  try {
    const all = JSON.parse(window.localStorage.getItem(NAMES) ?? '{}') as Record<string, string>
    return typeof all[id] === 'string' ? all[id] : null
  } catch {
    return null
  }
}
