/** On every screen: where the method and the credits live. */
export function SiteFooter() {
  return (
    <footer className="mt-16 border-t border-slate-800">
      <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-4 px-4 py-6 text-sm text-slate-500 lg:px-8">
        <p>CrashLens · an evidence summary, not legal advice</p>
        <nav aria-label="Footer" className="flex gap-6">
          <a href="?page=how-it-works" className="text-slate-300 underline underline-offset-4 hover:text-slate-100">How CrashLens works</a>
          <a href="?page=credits" className="text-slate-300 underline underline-offset-4 hover:text-slate-100">Credits &amp; licenses</a>
        </nav>
      </div>
    </footer>
  )
}
