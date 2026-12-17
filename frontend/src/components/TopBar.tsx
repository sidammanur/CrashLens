import { useRef, useState } from 'react'
import { ACCEPT } from '../lib/upload'
import { button, focusRing, size } from '../lib/ui'
import { REPO_URL } from './SiteFooter'

/** README anchor for the held-out real-world results (KITTI-TEST and Argoverse 2). */
export const RESULTS_URL = `${REPO_URL}/blob/main/README.md#real-world-measurement-accuracy-held-out`
const ANNOUNCE_KEY = 'crashlens.announcement.validation-v1'

const LINKS = [
  { label: 'How it works', href: '?page=how-it-works' },
  { label: 'Validation', href: '/#validation' },
  { label: 'Sample cases', href: '/#samples' },
  { label: 'Credits', href: '?page=credits' },
  { label: 'GitHub', href: REPO_URL, external: true },
] as const

const store = {
  get: (k: string) => { try { return window.localStorage.getItem(k) } catch { return null } },
  set: (k: string, v: string) => { try { window.localStorage.setItem(k, v) } catch { /* private mode: not remembered */ } },
}

/** One line in the accent at the very top, only with a real message; dismissing it is remembered on this device. */
function AnnouncementBar() {
  const [shown, setShown] = useState(() => store.get(ANNOUNCE_KEY) !== 'dismissed')
  if (!shown) return null
  return (
    <section aria-label="Announcement" className="bg-accent text-white">
      <div className="mx-auto flex h-10 max-w-[1200px] items-center justify-center gap-3 px-12 text-sm">
        <p className="truncate">Validated against KITTI and Argoverse 2 ground truth</p>
        <a href={RESULTS_URL} target="_blank" rel="noopener noreferrer" className={`shrink-0 underline underline-offset-4 ${focusRing}`}>
          See results →
        </a>
        <button type="button" aria-label="Dismiss announcement" onClick={() => { store.set(ANNOUNCE_KEY, 'dismissed'); setShown(false) }}
                className={`absolute right-4 flex h-8 w-8 items-center justify-center rounded-full text-lg hover:bg-white/15 ${focusRing}`}>
          ×
        </button>
      </div>
    </section>
  )
}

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
    <a key={l.label} href={l.href} className={`rounded text-sm text-slate-300 hover:text-slate-100 ${focusRing} ${extra}`}
       {...('external' in l ? { target: '_blank', rel: 'noopener noreferrer' } : {})}>
      {l.label}
    </a>
  )
  return (
    <div className="relative">
      <AnnouncementBar />
      <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-900">
        <div className="mx-auto flex h-16 max-w-[1200px] items-center justify-between gap-6 px-4 lg:px-8">
          <button type="button" onClick={onHome} className={`rounded font-serif text-2xl tracking-[-0.02em] text-slate-100 ${focusRing}`}>
            CrashLens
          </button>
          <nav aria-label="Site" className="hidden items-center gap-8 lg:flex">{LINKS.map((l) => link(l))}</nav>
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
