import type { ReactNode } from 'react'
import { focusRing } from '../lib/ui'

/** The system layer: square-edged, mono, engineered. Used for section markers, measured numbers, technical buttons and
 * the product-demo window. (Marketing cards and media panels use the rounded style in ui.tsx.) */

/** `// 01 · THESIS` then a dashed hairline running to the edge: starts every landing section. */
export function SectionMarker({ n, label, light = false }: { n: number; label: string; light?: boolean }) {
  return (
    <div className="flex items-center gap-4" aria-hidden="true">
      <span className={`shrink-0 font-mono text-xs uppercase tracking-[0.14em] ${light ? 'text-graphite-muted' : 'text-slate-500'}`}>
        {`// ${String(n).padStart(2, '0')} · ${label.toUpperCase()}`}
      </span>
      <span data-rule className={`h-px flex-1 border-t border-dashed ${light ? 'border-graphite-700' : 'border-slate-700'}`} />
    </div>
  )
}

/** A measured-number row: mono label column, a big thin numeral and its unit, one blunt footnote saying exactly what the
 * number is and isn't, MEASURED (ours) or CITED (someone else's), and the source. */
export function MeasuredRow({ label, value, unit, footnote, kind, href }: {
  label: string; value: string; unit?: string; footnote: ReactNode; kind: 'measured' | 'cited' | 'design'; href: string
}) {
  return (
    <div role="group" aria-label={`${label}: ${value}${unit ? ` ${unit}` : ''}`}
         className="grid gap-x-8 gap-y-2 border-b border-dashed border-slate-700 py-8 md:grid-cols-[220px_1fr_auto]">
      <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate-500">{label}</p>
      <div>
        <p className="flex items-baseline gap-2 text-slate-100">
          <span className="font-sans text-6xl font-extralight leading-none tracking-[-0.04em] lg:text-7xl">{value}</span>
          {unit && <span className="font-mono text-sm text-slate-500">{unit}</span>}
        </p>
        <p className="mt-3 max-w-xl font-mono text-sm leading-relaxed text-slate-500">{footnote}</p>
      </div>
      <div className="flex items-start gap-3 md:flex-col md:items-end">
        <span className={`border px-2 py-1 font-mono text-xs tracking-[0.14em] ${kind === 'measured' ? 'border-accent text-accent' : 'border-slate-700 text-slate-500'}`}>
          {kind === 'measured' ? 'MEASURED' : kind === 'cited' ? 'CITED' : 'BY DESIGN'}
        </span>
        <a href={href} target="_blank" rel="noopener noreferrer"
           className={`font-mono text-xs uppercase tracking-[0.14em] text-slate-500 underline-offset-4 hover:text-slate-100 hover:underline ${focusRing}`}>
          Source ↗
        </a>
      </div>
    </div>
  )
}

/** A square, mono, technical button/link ("VIEW A SAMPLE CASE"). */
export function SystemLink({ href, children, dark = false, className = '', onClick }: { href: string; children: ReactNode; dark?: boolean; className?: string; onClick?: () => void }) {
  return (
    <a href={href} onClick={onClick} className={`inline-flex h-12 items-center gap-3 border px-5 font-mono text-xs uppercase tracking-[0.14em] ${
      dark ? 'border-graphite bg-graphite text-white hover:bg-graphite-700' : 'border-slate-100 text-slate-100 hover:bg-slate-100 hover:text-white'} ${focusRing} ${className}`}>
      {children}
    </a>
  )
}

/** A product-demo window: a plain-language request in a pill, then a frosted window (titled like the app) over a softly
 * blurred backdrop made from our own render, with real product UI inside. */
export function ProductWindow({ request, title, backdrop, children, className = '' }: {
  request: string; title: string; backdrop: string; children: ReactNode; className?: string
}) {
  return (
    <div className={`relative overflow-hidden rounded-2xl border border-slate-800 ${className}`}>
      <img src={backdrop} alt="" aria-hidden="true" loading="lazy"
           className="absolute inset-0 h-full w-full scale-110 object-cover blur-2xl saturate-50" />
      <div aria-hidden="true" className="absolute inset-0 bg-white/30" />
      <div className="relative p-4 sm:p-8">
        <p className="mx-auto mb-4 w-fit max-w-full rounded-full border border-white/70 bg-white/70 px-4 py-2 font-mono text-sm text-slate-100 backdrop-blur sm:ml-4">
          {request}
        </p>
        <figure aria-label={title} className="overflow-hidden rounded-xl border border-white/70 bg-white/75 shadow-lift backdrop-blur-xl">
          <figcaption className="flex items-center gap-3 border-b border-slate-800 px-4 py-2">
            <span aria-hidden="true" className="flex gap-2">
              <span className="h-2 w-2 rounded-full bg-slate-700" /><span className="h-2 w-2 rounded-full bg-slate-700" /><span className="h-2 w-2 rounded-full bg-slate-700" />
            </span>
            <span className="font-mono text-xs text-slate-400">{title}</span>
          </figcaption>
          {children}
        </figure>
      </div>
    </div>
  )
}

/** The app's window frame for real product UI on app screens (no backdrop: a real case never sits on a sample's render). */
export function AppWindow({ title, children, className = '' }: { title: string; children: ReactNode; className?: string }) {
  return (
    <figure aria-label={title} className={`overflow-hidden rounded-2xl border border-slate-800 bg-white/80 backdrop-blur ${className}`}>
      <figcaption className="flex items-center gap-3 border-b border-slate-800 px-4 py-2">
        <span aria-hidden="true" className="flex gap-2">
          <span className="h-2 w-2 rounded-full bg-slate-700" /><span className="h-2 w-2 rounded-full bg-slate-700" /><span className="h-2 w-2 rounded-full bg-slate-700" />
        </span>
        <span className="truncate font-mono text-xs text-slate-400">{title}</span>
      </figcaption>
      {children}
    </figure>
  )
}
