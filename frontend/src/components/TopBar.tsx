import { useRef, useState } from 'react'
import { ACCEPT } from '../lib/upload'
import { button, focusRing, size } from '../lib/ui'
import { REPO_URL } from './SiteFooter'


const LINKS = [
  { label: 'How it works', href: '?page=how-it-works' },
  { label: 'Validation', href: '/#validation' },
  { label: 'Samples', href: '/#samples' },
  { label: 'Evidence', href: '?page=how-it-works#evidence' },
  { label: 'Credits', href: '?page=credits' },
  { label: 'GitHub', href: REPO_URL, external: true },
] as const

/** The sticky header on every page: wordmark, the site links (centred; a menu on small screens) and the main action. */
export function TopBar({ onHome, onPick }: { onHome: () => void; onPick: (file: File) => void }) {
  const picker = useRef<HTMLInputElement>(null)
  const [open, setOpen] = useState(false)
  const analyze = (
    <button type="button" onClick={() => picker.current?.click()} className={`${button.nav} ${size.md} pr-2`}>
      Analyze a video <span aria-hidden="true" className="inline-flex h-7 w-7 items-center justify-center">→</span>
    </button>
  )
  const link = (l: (typeof LINKS)[number], extra = '') => (
    <a key={l.label} href={l.href} className={`font-mono text-xs uppercase tracking-[0.14em] text-slate-400 hover:text-slate-100 ${focusRing} ${extra}`}
       {...('external' in l ? { target: '_blank', rel: 'noopener noreferrer' } : {})}>
      {l.label}
    </a>
  )
  return (
    <div className="relative">
      <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-900">
        <div className="mx-auto flex h-16 max-w-[1200px] items-center justify-between gap-6 px-4 lg:px-8">
          <button type="button" onClick={onHome} className={`rounded font-serif text-2xl tracking-[-0.02em] text-slate-100 ${focusRing}`}>
            CrashLens
          </button>
          <nav aria-label="Site" className="hidden items-center gap-7 lg:flex">{LINKS.map((l) => link(l))}</nav>
          <div className="flex items-center gap-2">
            <input ref={picker} type="file" accept={ACCEPT} className="sr-only" aria-label="Choose a video to upload" tabIndex={-1}
                   onChange={(e) => { const f = e.target.files?.[0]; if (f) onPick(f); e.target.value = '' }} />
            <span className="hidden sm:block">{analyze}</span>
            <button type="button" aria-label="Menu" aria-expanded={open} aria-controls="site-menu" onClick={() => setOpen(!open)}
                    className={`flex h-10 w-10 items-center justify-center rounded border border-slate-800 lg:hidden ${focusRing}`}>
              <span aria-hidden="true" className="text-lg">{open ? '×' : '≡'}</span>
            </button>
          </div>
        </div>
        {open && (
          <nav id="site-menu" aria-label="Menu" className="border-t border-slate-800 bg-slate-900 px-4 py-4 lg:hidden">
            <div className="flex flex-col gap-4">{LINKS.map((l) => link(l, 'py-1 text-base'))}</div>
            <div className="mt-4 sm:hidden">{analyze}</div>
          </nav>
        )}
      </header>
    </div>
  )
}
