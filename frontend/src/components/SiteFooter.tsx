/** On every screen: where the credits and the method live. */
export function SiteFooter() {
  return (
    <footer className="mx-auto flex max-w-[1600px] flex-wrap gap-x-4 gap-y-1 px-4 pb-6 pt-2 text-xs text-slate-500 lg:px-6">
      <a href="?page=credits" className="underline underline-offset-2 hover:text-slate-300">Credits &amp; licenses</a>
      <a href="?page=how-it-works" className="underline underline-offset-2 hover:text-slate-300">How CrashLens works</a>
    </footer>
  )
}
