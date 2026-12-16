import type { ButtonHTMLAttributes, HTMLAttributes, ReactNode } from 'react'
import { badge, type BadgeTone, button, type ButtonSize, type ButtonVariant, card, size as sizes } from '../lib/ui'

/** Design B's shared components. Everything that looks like a button, card, badge or state uses these. */

export function Button({ variant = 'primary', size = 'md', className = '', type = 'button', ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant; size?: ButtonSize }) {
  return <button type={type} className={`${button[variant]} ${sizes[size]} ${className}`} {...rest} />
}

export function Card({ className = '', ...rest }: HTMLAttributes<HTMLDivElement>) {
  return <div className={`${card} ${className}`} {...rest} />
}

export function Badge({ tone = 'neutral', className = '', children }: { tone?: BadgeTone; className?: string; children: ReactNode }) {
  return <span className={`inline-flex h-6 items-center gap-1 rounded px-2 text-xs font-semibold ${badge[tone]} ${className}`}>{children}</span>
}

/** A loading placeholder in the shape of what is coming; announced once by its label. */
export function Skeleton({ label, className = '' }: { label: string; className?: string }) {
  return <div role="status" aria-label={label} className={`rounded bg-slate-800 ${className}`} />
}

/** Something went wrong: say what, and what to do next. Announced to screen readers. */
export function ErrorState({ title, next, children }: { title: string; next: string; children?: ReactNode }) {
  return (
    <div role="alert" className="rounded-lg border border-red-800 bg-red-950 p-4 text-sm text-red-200">
      <p className="font-semibold">{title}</p>
      <p className="mt-1">{next}</p>
      {children}
    </div>
  )
}

/** Nothing here yet: say why, and how to fill it. */
export function EmptyState({ title, body, children }: { title: string; body: string; children?: ReactNode }) {
  return (
    <div className="rounded-lg border border-dashed border-slate-700 p-6 text-center text-sm">
      <p className="font-semibold text-slate-200">{title}</p>
      <p className="mt-1 text-slate-400">{body}</p>
      {children}
    </div>
  )
}
