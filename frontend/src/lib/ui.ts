/** Design B's shared class recipes: every button, card, field and badge in the app is built from these, so there is one
 * radius scale (6 px controls, 8 px cards), one elevation (shadow-hair) and one focus ring. Spacing is the 4-pt scale. */

export const focusRing = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent'

const base = `inline-flex items-center justify-center gap-2 whitespace-nowrap rounded font-semibold ${focusRing} disabled:cursor-not-allowed`

export const button = {
  primary: `${base} bg-accent text-white hover:bg-accent-hover disabled:bg-slate-700 disabled:text-slate-300`,
  secondary: `${base} border border-slate-700 bg-slate-900 text-slate-100 shadow-hair hover:bg-slate-950 disabled:text-slate-500`,
  ghost: `${base} text-accent underline-offset-4 hover:underline disabled:text-slate-500`,
  danger: `${base} border border-red-700 bg-slate-900 text-red-300 hover:bg-red-950 disabled:text-slate-500`,
} as const

export const size = { sm: 'h-8 px-3 text-sm', md: 'h-10 px-4 text-sm', lg: 'h-12 px-6 text-base' } as const

export type ButtonVariant = keyof typeof button
export type ButtonSize = keyof typeof size

export const btn = (variant: ButtonVariant = 'primary', s: ButtonSize = 'md'): string => `${button[variant]} ${size[s]}`

export const card = 'rounded-lg border border-slate-800 bg-slate-900 shadow-hair'

export const input =
  'h-10 w-full rounded border border-slate-700 bg-slate-900 px-3 text-sm focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent-soft disabled:bg-slate-950 disabled:text-slate-500'

export const textarea =
  'w-full rounded border border-slate-700 bg-slate-900 px-3 py-2 text-sm focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent-soft'

export const badge = {
  neutral: 'bg-slate-950 text-slate-300',
  ok: 'bg-emerald-950 text-emerald-300',
  warn: 'bg-warn-soft text-warn-ink',
  bad: 'bg-red-900 text-red-200',
  accent: 'bg-accent-soft text-accent',
} as const

export type BadgeTone = keyof typeof badge
