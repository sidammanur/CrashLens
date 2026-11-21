/** The case to open: ?case=<id>, or null for the upload screen. */
export function caseIdFromUrl(search: string): string | null {
  const id = new URLSearchParams(search).get('case')
  return id && id.trim() ? id : null
}

export function pushCase(id: string): void {
  window.history.pushState({}, '', `?case=${encodeURIComponent(id)}`)
}

export function pushHome(): void {
  window.history.pushState({}, '', window.location.pathname)
}
