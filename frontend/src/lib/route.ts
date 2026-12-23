/** The case named in the URL (?case=<id>), or null. */
export function caseIdFromUrl(search: string): string | null {
  const id = new URLSearchParams(search).get('case')
  return id && id.trim() ? id : null
}

const OPENED_KEY = 'crashlens.openedCases'

function openedThisVisit(): string[] {
  try {
    const raw = window.sessionStorage.getItem(OPENED_KEY)
    return raw ? (JSON.parse(raw) as string[]) : []
  } catch {
    return []
  }
}

/** Remember that this tab opened a case (so a reload keeps it). */
export function rememberCase(id: string): void {
  try {
    const ids = openedThisVisit()
    if (!ids.includes(id)) window.sessionStorage.setItem(OPENED_KEY, JSON.stringify([...ids, id]))
  } catch {
    /* storage unavailable: a reload just returns to the upload screen */
  }
}

/**
 * The case to show when the site opens. A fresh visit always starts at the upload prompt: a ?case= left over in
 * the address bar, history or a bookmark is cleared rather than opened. Only a case this tab opened itself (after
 * an upload, or from "Earlier cases") survives a reload.
 */
export function initialCase(search: string): string | null {
  const id = caseIdFromUrl(search)
  if (!id) return null
  if (openedThisVisit().includes(id) || id.startsWith('sample-')) return id // a sample is public data: make demo links straight to one
  window.history.replaceState({}, '', window.location.pathname)
  return null
}

export function pushCase(id: string): void {
  rememberCase(id)
  window.history.pushState({}, '', `?case=${encodeURIComponent(id)}`)
}

export function pushHome(): void {
  window.history.pushState({}, '', window.location.pathname)
}

export function pushPage(page: string): void {
  window.history.pushState({}, '', `?page=${encodeURIComponent(page)}`)
}
