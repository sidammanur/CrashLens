export const REPO_URL = 'https://github.com/sidammanur/CrashLens'

/** On every screen: who made it, where the method and the credits live, and the source. */
export function SiteFooter() {
  return (
    <footer className="mt-16 border-t border-slate-800">
      <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-4 px-4 py-6 text-sm text-slate-500 lg:px-8">
        <p>© 2026 CrashLens contributors</p>
        <nav aria-label="Footer" className="flex flex-wrap gap-x-6 gap-y-2">
          <a href="?page=how-it-works" className="text-slate-300 underline underline-offset-4 hover:text-slate-100">How it works</a>
          <a href="?page=credits" className="text-slate-300 underline underline-offset-4 hover:text-slate-100">Credits &amp; licenses</a>
          <a href={REPO_URL} target="_blank" rel="noopener noreferrer" className="text-slate-300 underline underline-offset-4 hover:text-slate-100">GitHub</a>
        </nav>
      </div>
    </footer>
  )
}
