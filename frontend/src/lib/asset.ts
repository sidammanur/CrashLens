/**
 * The site can be served from a subpath (GitHub Pages: /CrashLens/), so a file in public/ must not be fetched as
 * "/samples/...". asset('/samples/x.json') prefixes Vite's base: '/samples/x.json' in dev, '/CrashLens/samples/x.json'
 * on Pages.
 */
export function asset(path: string): string {
  const base = import.meta.env.BASE_URL.replace(/\/$/, '')
  return `${base}${path.startsWith('/') ? path : `/${path}`}`
}

/** A link to a section of the landing page (#how-it-works), from any page. */
export const home = (hash = ''): string => `${import.meta.env.BASE_URL}${hash}`

/** true in the public static build (GitHub Pages): no API, so no uploads, cases or earlier cases. */
export const STATIC = import.meta.env.VITE_STATIC === '1'
