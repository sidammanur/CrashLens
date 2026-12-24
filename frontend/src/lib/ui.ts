/** Shared class recipes: every button, card, field and badge in the app is built from these, so there is one radius
 * scale (tailwind.config.js), one border style and one focus ring. Spacing is the 8-point rhythm. */

export const focusRing = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-[3px] focus-visible:outline-accent'

const base = `inline-flex min-h-[44px] items-center justify-center gap-3 whitespace-nowrap rounded font-sans font-medium ${focusRing} disabled:cursor-not-allowed`

export const button = {
  /** light fill, dark text: the one main action on a screen ("Analyze a video", "Start") */
  primary: `${base} bg-ink text-page hover:bg-white disabled:bg-line2 disabled:text-ink3`,
  /** a thin line around plain text */
  secondary: `${base} border border-line2 text-ink hover:border-line3 disabled:text-ink3`,
  /** accent outline ("Replay") */
  accent: `${base} border border-accent text-accent-text hover:bg-accent hover:text-page disabled:border-line2 disabled:text-ink3`,
  ghost: `${base} text-ink underline underline-offset-4 hover:text-white disabled:text-ink3`,
  danger: `${base} border border-bad text-bad hover:bg-bad hover:text-page disabled:text-ink3`,
  light: `${base} bg-ink text-page hover:bg-white`,
  outlineLight: `${base} border border-line2 text-ink hover:border-line3`,
  nav: `${base} bg-ink text-page hover:bg-white`,
} as const

export const size = { sm: 'px-3 text-sm', md: 'px-4 text-[15px]', lg: 'px-5 text-base' } as const // every size is at least 44 px tall

export type ButtonVariant = keyof typeof button
export type ButtonSize = keyof typeof size

export const btn = (variant: ButtonVariant = 'primary', s: ButtonSize = 'md'): string => `${button[variant]} ${size[s]}`

/** kept for older call sites: no chips, plain text */
export const arrowChip: Record<ButtonVariant, string> = {
  primary: '', secondary: '', accent: '', ghost: '', danger: '', light: '', outlineLight: '', nav: '',
}

/** no cards: a group is a block with a hairline above it */
export const card = 'border-t border-line pt-4'

export const input =
  'min-h-[44px] w-full rounded border border-line2 bg-page px-3 text-[15px] text-ink focus:border-accent focus:outline-none disabled:text-ink3'

export const textarea =
  'w-full rounded border border-line2 bg-page px-3 py-2 text-[15px] text-ink focus:border-accent focus:outline-none'

/** no badges: tones only color a word (always beside a word that says the same) */
export const badge = {
  neutral: 'text-ink2',
  ok: 'text-ink2',
  warn: 'text-accent-text',
  bad: 'text-bad',
  accent: 'text-accent-text',
} as const

export type BadgeTone = keyof typeof badge

export const reducedMotion = (): boolean =>
  typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
