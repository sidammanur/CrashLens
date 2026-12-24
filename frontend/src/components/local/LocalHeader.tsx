import { REPO_URL } from '../SiteFooter'

/** The mark: a viewfinder with the accent cross. */
export function Mark() {
  return (
    <svg aria-hidden="true" width="28" height="28" viewBox="0 0 34 34" fill="none">
      <path d="M2 10V2h8M24 2h8v8M32 24v8h-8M10 32H2v-8" stroke="#E8EBE5" strokeWidth="2" />
      <path d="M9 21h16M17 9v16" stroke="#F0A532" strokeWidth="2" />
    </svg>
  )
}

/** The local app's header: the wordmark home; on the first screen Samples, About (the public site's landing page,
 * ?page=site) and GitHub, in a case "Start over". */
export function LocalHeader({ onHome, inCase }: { onHome: () => void; inCase: boolean }) {
  return (
    <header className="mx-auto flex h-[88px] max-w-[1240px] items-center justify-between gap-6 px-5">
      <button type="button" onClick={onHome} className="flex min-h-[44px] items-center gap-3 text-[19px] font-semibold tracking-[-0.02em] text-ink">
        <Mark />CrashLens
      </button>
      <nav aria-label="Main" className="flex items-center gap-7 text-[15px] text-ink2">
        {inCase ? (
          <button type="button" onClick={onHome} className="min-h-[44px] hover:text-white">Start over</button>
        ) : (
          <>
            <a href="?page=samples" className="leading-[44px] hover:text-white">Samples</a>
            <a href="?page=site" className="leading-[44px] hover:text-white">About</a>
            <a href={REPO_URL} className="leading-[44px] hover:text-white">GitHub</a>
          </>
        )}
      </nav>
    </header>
  )
}
