import { useEffect, useId, useRef, useState, type AnchorHTMLAttributes, type ButtonHTMLAttributes, type HTMLAttributes, type KeyboardEvent, type ReactNode } from 'react'
import { arrowChip, badge, type BadgeTone, button, type ButtonSize, type ButtonVariant, card, focusRing, reducedMotion, size as sizes } from '../lib/ui'

/** The shared components. Everything that looks like a button, card, badge, chip, tab or state uses these. */

function ArrowChip({ variant }: { variant: ButtonVariant }) {
  return (
    <span data-arrow-chip aria-hidden="true"
          className={`inline-flex h-8 w-8 items-center justify-center rounded-sm text-base leading-none ${arrowChip[variant]}`}>
      →
    </span>
  )
}

type Common = { variant?: ButtonVariant; size?: ButtonSize; arrow?: boolean }

export function Button({ variant = 'primary', size = 'md', arrow = false, className = '', type = 'button', children, ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & Common) {
  return (
    <button type={type} className={`${button[variant]} ${sizes[size]} ${arrow && size !== 'lg' ? 'pr-1' : ''} ${className}`} {...rest}>
      {children}
      {arrow && <ArrowChip variant={variant} />}
    </button>
  )
}

/** A link that looks like a button (navigation, not an action). */
export function ButtonLink({ variant = 'primary', size = 'md', arrow = false, className = '', children, ...rest }:
  AnchorHTMLAttributes<HTMLAnchorElement> & Common) {
  return (
    <a className={`${button[variant]} ${sizes[size]} ${arrow && size !== 'lg' ? 'pr-1' : ''} ${className}`} {...rest}>
      {children}
      {arrow && <ArrowChip variant={variant} />}
    </a>
  )
}

export function Card({ className = '', ...rest }: HTMLAttributes<HTMLDivElement>) {
  return <div className={`${card} ${className}`} {...rest} />
}

export function Badge({ tone = 'neutral', className = '', children }: { tone?: BadgeTone; className?: string; children: ReactNode }) {
  return <span className={`inline-flex h-6 items-center gap-1 rounded-full px-3 text-xs font-semibold ${badge[tone]} ${className}`}>{children}</span>
}

/** A small rounded tag with a leading dot ("Runs on" facts). */
export function Pill({ children, dot = 'bg-accent', className = '' }: { children: ReactNode; dot?: string; className?: string }) {
  return (
    <span className={`inline-flex h-8 items-center gap-2 rounded-full border border-line bg-panel px-3 text-sm text-ink2 ${className}`}>
      <span aria-hidden="true" className={`h-2 w-2 rounded-full ${dot}`} />
      {children}
    </span>
  )
}

export function Eyebrow({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <p className={`eyebrow ${className}`}>{children}</p>
}

/** Eyebrow, then an H2 whose key phrase sits on its own line in italic serif accent. */
export function SectionHeading({ eyebrow, title, accent, sub, className = '', id, light = false }: {
  eyebrow?: string; title: string; accent?: string; sub?: string; className?: string; id?: string; light?: boolean
}) {
  return (
    <div className={className}>
      {eyebrow && <Eyebrow className={light ? 'text-ink2' : ''}>{eyebrow}</Eyebrow>}
      <h2 id={id} className={`h-section mt-4 ${light ? 'text-white' : ''}`}>
        {title}
        {accent && <> <span className={`accent-italic ${light ? 'text-accent' : ''}`}>{accent}</span></>}
      </h2>
      {sub && <p className={`mt-4 max-w-xl text-lg ${light ? 'text-ink2' : 'text-ink3'}`}>{sub}</p>}
    </div>
  )
}

/** A measurement readout over video or the replay: mono label, value in a box ("B · 35 mph", "GAP 1.8 s"). */
export function MeasureChip({ label, value, tone = 'dark', className = '' }: { label: string; value: string; tone?: 'dark' | 'A' | 'B'; className?: string }) {
  const bg = tone === 'A' ? 'bg-car-a' : tone === 'B' ? 'bg-car-b' : 'bg-panel/80'
  return (
    <span aria-label={`${label} ${value}`} className={`inline-flex items-center gap-2 rounded-sm py-1 pl-2 pr-1 font-mono text-xs ${tone === 'A' || tone === 'B' ? 'text-page' : 'text-white'} backdrop-blur ${bg} ${className}`}>
      <span aria-hidden="true" className="uppercase tracking-wider opacity-80">{label}</span>
      <span aria-hidden="true" className="rounded-sm bg-white px-2 py-0.5 text-ink">{value}</span>
    </span>
  )
}

/** A frosted segmented control over media (sample switching, camera views): a radio group, one tab stop, arrow keys
 * move the choice and the focus, wrapping at the ends. */
export function Segmented<T extends string>({ label, options, value, onChange, className = '', compact = false }: {
  label: string; options: readonly { id: T; label: string }[]; value: T; onChange: (v: T) => void; className?: string
  /** smaller buttons, so four options fit across a phone */
  compact?: boolean
}) {
  const refs = useRef<(HTMLButtonElement | null)[]>([])
  const onKey = (e: KeyboardEvent, k: number) => {
    const step = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0
    if (!step) return
    e.preventDefault()
    const next = (k + step + options.length) % options.length
    onChange(options[next].id)
    refs.current[next]?.focus()
  }
  return (
    <div role="radiogroup" aria-label={label}
         className={`inline-flex max-w-full gap-1 overflow-x-auto rounded-full border border-white/20 bg-panel/55 p-1 text-sm font-medium text-white backdrop-blur-md ${className}`}>
      {options.map((o, k) => (
        <button key={o.id} ref={(el) => { refs.current[k] = el }} type="button" role="radio" aria-checked={value === o.id}
                tabIndex={value === o.id ? 0 : -1} onClick={() => onChange(o.id)} onKeyDown={(e) => onKey(e, k)}
                className={`shrink-0 whitespace-nowrap rounded-full ${compact ? 'px-2.5 py-1.5 text-[13px]' : 'px-4 py-2'} ${focusRing} ${value === o.id ? 'bg-white/25' : 'text-white/80 hover:text-white'}`}>
          {o.label}
        </button>
      ))}
    </div>
  )
}

/** Rows separated by thin rules, a circular +/x toggle on the right; one row open at a time. */
export function Accordion({ items, className = '' }: { items: readonly { q: string; a: ReactNode }[]; className?: string }) {
  const [open, setOpen] = useState<number | null>(null)
  const id = useId()
  return (
    <div className={`border-t border-line ${className}`}>
      {items.map((it, k) => {
        const isOpen = open === k
        return (
          <div key={it.q} className="border-b border-line">
            <h3 className="m-0">
              <button type="button" aria-expanded={isOpen} aria-controls={`${id}-${k}`} onClick={() => setOpen(isOpen ? null : k)}
                      className={`flex w-full items-center justify-between gap-6 py-6 text-left text-lg font-medium text-ink ${focusRing}`}>
                {it.q}
                <span aria-hidden="true" className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-line text-[17px] text-ink">
                  {isOpen ? '×' : '+'}
                </span>
              </button>
            </h3>
            <div id={`${id}-${k}`} hidden={!isOpen} className="max-w-3xl pb-6 text-ink3">{it.a}</div>
          </div>
        )
      })}
    </div>
  )
}

/** A numbered row: mono index, small mono category, serif title, a muted line and an arrow; the active row is underlined in the accent. */
export function NumberedRow({ index, category, title, line, active = false, onSelect }: {
  index: number; category: string; title: string; line?: ReactNode; active?: boolean; onSelect: () => void
}) {
  return (
    <button type="button" aria-pressed={active} onClick={onSelect}
            className={`group relative grid w-full grid-cols-[48px_1fr_24px] items-start gap-4 border-b border-line py-6 text-left ${focusRing}`}>
      <span className={`font-mono text-sm ${active ? 'text-accent-text' : 'text-ink3'}`}>{String(index).padStart(2, '0')}</span>
      <span>
        <span className="eyebrow block">{category}</span>
        <span className="mt-1 block font-serif text-2xl leading-tight text-ink">{title}</span>
        {line && <span className="mt-2 block text-sm text-ink3">{line}</span>}
      </span>
      <span aria-hidden="true" className={`pt-6 text-lg ${active ? 'text-accent-text' : 'text-ink3 group-hover:text-ink2'}`}>→</span>
      {active && <span aria-hidden="true" className="absolute -bottom-px left-0 h-0.5 w-1/3 bg-accent" />}
    </button>
  )
}

/** A graphite panel with a soft glow of the accent behind its content. */
export function DarkPanel({ children, className = '' }: { children: ReactNode; className?: string }) {
  return (
    <div className={`relative overflow-hidden rounded-2xl bg-panel text-ink ${className}`}>
      <div aria-hidden="true" className="pointer-events-none absolute inset-0"
           style={{ background: 'radial-gradient(ellipse 50% 60% at 50% 40%, rgba(11,101,96,0.55), transparent 70%)' }} />
      <div className="relative">{children}</div>
    </div>
  )
}

/** Fades and slides a section in, once, when it first comes into view; shown at once under reduced motion. */
export function Reveal({ children, className = '', as: Tag = 'div' }: { children: ReactNode; className?: string; as?: 'div' | 'section' }) {
  const ref = useRef<HTMLDivElement>(null)
  const [visible, setVisible] = useState(() => reducedMotion() || typeof IntersectionObserver === 'undefined')
  useEffect(() => {
    if (visible || !ref.current) return
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { setVisible(true); io.disconnect() }
    }, { rootMargin: '0px 0px -10% 0px' })
    io.observe(ref.current)
    return () => io.disconnect()
  }, [visible])
  return <Tag ref={ref} className={`reveal ${visible ? 'is-visible' : ''} ${className}`}>{children}</Tag>
}

/** A loading placeholder in the shape of what is coming; announced once by its label. */
export function Skeleton({ label, className = '' }: { label: string; className?: string }) {
  return <div role="status" aria-label={label} className={`animate-pulse rounded-xl bg-line ${className}`} />
}

/** Something went wrong: say what, and what to do next. Announced to screen readers. */
export function ErrorState({ title, next, children }: { title: string; next: string; children?: ReactNode }) {
  return (
    <div role="alert" className="rounded-xl border border-bad bg-bad p-4 text-sm text-bad">
      <p className="font-semibold">{title}</p>
      <p className="mt-1">{next}</p>
      {children}
    </div>
  )
}

/** Nothing here yet: say why, and how to fill it. */
export function EmptyState({ title, body, children }: { title: string; body: string; children?: ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-line2 p-6 text-center text-sm">
      <p className="font-semibold text-ink">{title}</p>
      <p className="mt-1 text-ink2">{body}</p>
      {children}
    </div>
  )
}
