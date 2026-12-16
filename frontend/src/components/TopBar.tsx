import { useRef } from 'react'
import { ACCEPT } from '../lib/upload'
import { REPO_URL } from './SiteFooter'

/** Graphite top bar on every page: back to the start, the method and credits, and a one-click way to analyze a
 * video (a video can also be dropped anywhere on a case page). */
export function TopBar({ onHome, onPick }: { onHome: () => void; onPick: (file: File) => void }) {
  const picker = useRef<HTMLInputElement>(null)
  return (
    <div className="sticky top-0 z-30 bg-topbar text-topbar-ink">
      <div className="mx-auto flex h-14 max-w-[1200px] items-center justify-between gap-4 px-4 lg:px-8">
        <button type="button" onClick={onHome} className="rounded text-base font-semibold tracking-[0.04em] text-topbar-ink hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white">
          CrashLens
        </button>
        <nav aria-label="Site" className="flex items-center gap-4 sm:gap-6">
          <a href="?page=how-it-works" className="hidden text-sm text-topbar-ink/90 hover:underline sm:inline">How it works</a>
          <a href="?page=credits" className="hidden text-sm text-topbar-ink/90 hover:underline md:inline">Credits</a>
          <a href={REPO_URL} target="_blank" rel="noopener noreferrer" className="hidden text-sm text-topbar-ink/90 hover:underline md:inline">GitHub</a>
          <input
            ref={picker} type="file" accept={ACCEPT} className="sr-only" aria-label="Choose a video to upload" tabIndex={-1}
            onChange={(e) => { const f = e.target.files?.[0]; if (f) onPick(f); e.target.value = '' }}
          />
          <button
            type="button" onClick={() => picker.current?.click()}
            className="h-9 rounded bg-accent px-4 text-sm font-semibold text-white hover:bg-[#0e7c76] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
          >
            Analyze a video
          </button>
        </nav>
      </div>
    </div>
  )
}
