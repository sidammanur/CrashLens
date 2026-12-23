/** Shared class recipes: every button, card, field and badge in the app is built from these, so there is one radius
 * scale (tailwind.config.js), one border style and one focus ring. Spacing is the 8-point rhythm. */

export const focusRing = 'focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-road-yellow'

const base = `inline-flex items-center justify-center gap-3 whitespace-nowrap rounded font-semibold ${focusRing} disabled:cursor-not-allowed`

export const button = {
  /** accent fill, white text (the main action) */
  primary: `${base} bg-road-yellow text-road-ink hover:brightness-95 disabled:bg-slate-700 disabled:text-slate-300`, // the one yellow button
  /** white, 1 px border */
  secondary: `${base} border border-slate-700 bg-slate-900 text-slate-100 hover:border-slate-600 hover:bg-slate-950 disabled:text-slate-500`,
  ghost: `${base} text-accent underline-offset-4 hover:underline disabled:text-slate-500`,
  danger: `${base} border border-red-700 bg-slate-900 text-red-300 hover:bg-red-950 disabled:text-slate-500`,
  /** on a dark panel: white button */
  light: `${base} bg-white text-slate-100 hover:bg-slate-950`,
  /** on a dark panel: outlined */
  outlineLight: `${base} border border-white/30 text-white hover:border-white/60`,
  /** the header's call to action: a graphite pill */
  nav: `${base} border border-road-ink text-road-ink hover:bg-road-ink hover:text-road-page`,
} as const

export const size = { sm: 'h-8 px-3 text-sm', md: 'h-10 px-4 text-sm', lg: 'h-12 px-6 text-base' } as const // even padding: centered text

export type ButtonVariant = keyof typeof button
export type ButtonSize = keyof typeof size

export const btn = (variant: ButtonVariant = 'primary', s: ButtonSize = 'md'): string => `${button[variant]} ${size[s]}`

/** the square arrow chip inside a button, coloured for the button it sits in */
export const arrowChip: Record<ButtonVariant, string> = {
  primary: 'text-road-ink',
  secondary: 'text-slate-400',
  ghost: '',
  danger: '',
  light: 'bg-accent-soft text-accent',
  outlineLight: 'text-white',
  nav: 'text-white',
}

export const card = 'rounded-xl border border-slate-800 bg-slate-900'

export const input =
  'h-10 w-full rounded border border-slate-700 bg-slate-900 px-3 text-sm focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent-soft disabled:bg-slate-950 disabled:text-slate-500'

export const textarea =
  'w-full rounded border border-slate-700 bg-slate-900 px-3 py-2 text-sm focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent-soft'

export const badge = {
  neutral: 'bg-slate-950 text-slate-300 border border-slate-800',
  ok: 'bg-emerald-950 text-emerald-300',
  warn: 'bg-warn-soft text-warn-ink',
  bad: 'bg-red-900 text-red-200',
  accent: 'bg-accent-soft text-accent',
} as const

export type BadgeTone = keyof typeof badge

export const reducedMotion = (): boolean =>
  typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
