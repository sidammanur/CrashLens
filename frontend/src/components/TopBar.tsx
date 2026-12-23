import { useRef, useState } from 'react'
import { ACCEPT } from '../lib/upload'
import { REPO_URL } from './SiteFooter'
import { home, STATIC } from '../lib/asset'

const LINKS = [
  { label: 'Samples', href: home('#samples') },
  { label: 'How it works', href: home('#how-it-works') },
  { label: 'GitHub', href: REPO_URL, external: true },
] as const

// the one header button: outlined, so the hero's yellow button stays the only filled one on the page
const action = 'road-focus road-label inline-flex h-10 items-center rounded-road border border-road-ink px-4 text-road-ink hover:bg-road-ink hover:text-road-page'

/** `hideAction`: on the local landing page, whose hero already has the same button. The sticky header on every page: wordmark, the site links (centred; a menu on small screens) and the main action. */
export function TopBar({ onHome, onPick, hideAction = false }: { onHome: () => void; onPick: (file: File) => void; hideAction?: boolean }) {
  const picker = useRef<HTMLInputElement>(null)
  const [open, setOpen] = useState(false)
  // The static site has no server to upload to: the button goes to the "run it locally" page instead.
  const analyze = STATIC ? (
    <a href="?page=analyze" className={action}>Run it on your computer</a>
  ) : (
    <button type="button" onClick={() => picker.current?.click()} className={action}>Analyze a video</button>
  )
  const link = (l: (typeof LINKS)[number], extra = '') => (
    <a key={l.label} href={l.href} className={`road-focus road-label rounded-road text-road-ink2 hover:text-road-ink ${extra}`}
       {...('external' in l ? { target: '_blank', rel: 'noopener noreferrer' } : {})}>
      {l.label}
    </a>
  )
  return (
    <div className="relative">
      <header className="sticky top-0 z-30 border-b border-road-line bg-road-page font-road">
        <div className="relative mx-auto flex h-16 max-w-[1200px] items-center justify-between gap-6 px-4 lg:px-8">
          <button type="button" onClick={onHome} className="road-focus road-title rounded-road text-road-ink">
            CrashLens
          </button>
          <nav aria-label="Site" className="absolute left-1/2 hidden -translate-x-1/2 items-center gap-8 lg:flex">{LINKS.map((l) => link(l))}</nav>
          <div className="flex items-center gap-2">
            <input ref={picker} type="file" accept={ACCEPT} className="sr-only" aria-label="Choose a video to upload" tabIndex={-1}
                   onChange={(e) => { const f = e.target.files?.[0]; if (f) onPick(f); e.target.value = '' }} />
            {!hideAction && <span className="hidden sm:block">{analyze}</span>}
            <button type="button" aria-label="Menu" aria-expanded={open} aria-controls="site-menu" onClick={() => setOpen(!open)}
                    className="road-focus flex h-10 w-10 items-center justify-center rounded-road border border-road-line text-road-ink lg:hidden">
              <span aria-hidden="true" className="road-body">{open ? '×' : '≡'}</span>
            </button>
          </div>
        </div>
        {open && (
          <nav id="site-menu" aria-label="Menu" className="border-t border-road-line bg-road-page px-4 py-4 lg:hidden">
            <div className="flex flex-col gap-4">{LINKS.map((l) => link(l, 'py-1 text-base'))}</div>
            {!hideAction && <div className="mt-4 sm:hidden">{analyze}</div>}
          </nav>
        )}
      </header>
    </div>
  )
}
