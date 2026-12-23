export const REPO_URL = 'https://github.com/sidammanur/CrashLens'

const LINKS = [
  ['GitHub', REPO_URL],
  ['Credits', '?page=credits'],
  ['License', `${REPO_URL}/blob/main/LICENSE`],
] as const

/** The landing's footer on every other page: Not legal advice, then GitHub, Credits and License. */
export function SiteFooter() {
  return (
    <footer className="mx-auto max-w-[1200px] px-5 font-sans">
      <div className="flex flex-wrap justify-between gap-x-7 gap-y-1 border-t border-line pb-[34px] pt-[22px] text-[14px] text-ink3">
        <span className="leading-[44px]">Not legal advice</span>
        <span className="flex gap-7">
          {LINKS.map(([label, href]) => <a key={label} href={href} className="leading-[44px] hover:text-ink">{label}</a>)}
        </span>
      </div>
    </footer>
  )
}
