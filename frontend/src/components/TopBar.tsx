import { home, STATIC } from '../lib/asset'
import { Mark } from './local/LocalHeader'
import { REPO_URL } from './SiteFooter'

const LINKS = [
  { label: 'Samples', href: '?page=samples' },
  { label: 'Results', href: home('#trials') },
  { label: 'GitHub', href: REPO_URL },
] as const

/** The site's header on every page but the landing (which draws the same one from the mockup): the mark home, Samples,
 * Results and GitHub, and "Analyze a video" (Run it yourself on the public site; the drop screen on this computer).
 * On phones only the mark and the button show, as on the landing. */
export function TopBar({ onHome }: { onHome: () => void }) {
  return (
    <header className="mx-auto flex h-[88px] max-w-[1200px] items-center justify-between gap-6 px-5 font-sans">
      <button type="button" onClick={onHome} className="flex min-h-[44px] items-center gap-3 text-[21px] font-semibold tracking-[-0.02em] text-ink">
        <Mark />CrashLens
      </button>
      <nav aria-label="Site" className="flex items-center gap-[30px] text-[15px] font-medium">
        {LINKS.map((l) => (
          <a key={l.label} href={l.href} className="hidden leading-[44px] text-ink hover:text-white md:inline">{l.label}</a>
        ))}
        <a href={STATIC ? home('#run') : home()} className="rounded bg-ink px-[18px] leading-[44px] text-page hover:bg-white">Analyze a video</a>
      </nav>
    </header>
  )
}
