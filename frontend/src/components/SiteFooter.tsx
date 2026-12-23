export const REPO_URL = 'https://github.com/sidammanur/CrashLens'

const LINKS = [
  ['GitHub', REPO_URL],
  ['Credits', '?page=credits'],
  ['License', `${REPO_URL}/blob/main/LICENSE`],
] as const

/** One line on every page: GitHub, Credits, License, and that it isn't legal advice (brief section 5). */
export function SiteFooter() {
  return (
    <footer className="border-t border-line2 bg-page font-sans text-ink2">
      <div className="t-small mx-auto flex max-w-[1200px] flex-wrap items-center gap-x-6 gap-y-2 px-4 py-6 lg:px-8">
        {LINKS.map(([label, href]) => (
          <a key={label} href={href} className="focus-ring rounded hover:text-ink hover:underline"
             {...(href.startsWith('http') ? { target: '_blank', rel: 'noopener noreferrer' } : {})}>
            {label}
          </a>
        ))}
        <span>Not legal advice</span>
      </div>
    </footer>
  )
}
