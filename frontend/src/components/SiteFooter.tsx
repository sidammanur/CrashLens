import { focusRing } from '../lib/ui'
import { home } from '../lib/asset'

export const REPO_URL = 'https://github.com/sidammanur/CrashLens'

const COLUMNS = [
  { title: 'Product', links: [['Analyze a video', '?page=analyze'], ['Sample cases', home('#samples')]] },
  { title: 'Docs', links: [['How it works', '?page=how-it-works'], ['Validation', home('#validation')], ['Credits & licenses', '?page=credits']] },
  { title: 'Project', links: [['GitHub', REPO_URL], ['License', `${REPO_URL}/blob/main/LICENSE`], ['Report an issue', `${REPO_URL}/issues/new`]] },
] as const

/** Graphite footer on every page: wordmark and one line, link columns, and a mono bottom line. */
export function SiteFooter() {
  return (
    <footer className="mt-24 bg-graphite text-graphite-ink">
      <div className="mx-auto max-w-[1200px] px-4 pb-8 pt-16 lg:px-8">
        <div className="grid gap-12 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
          <div>
            <p className="font-serif text-3xl tracking-[-0.02em] text-white">CrashLens</p>
            <p className="mt-4 max-w-xs text-graphite-muted">Measured crash reconstruction from a single dashcam.</p>
          </div>
          {COLUMNS.map((c) => (
            <nav key={c.title} aria-label={c.title}>
              <p className="eyebrow text-graphite-muted">{c.title}</p>
              <ul className="mt-4 space-y-3">
                {c.links.map(([label, href]) => (
                  <li key={label}>
                    <a href={href} className={`rounded text-sm text-graphite-ink hover:text-white hover:underline ${focusRing}`}
                       {...(href.startsWith('http') ? { target: '_blank', rel: 'noopener noreferrer' } : {})}>
                      {label}
                    </a>
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </div>
        <p className="mt-16 border-t border-graphite-700 pt-6 font-mono text-xs uppercase tracking-[0.14em] text-graphite-muted">
          © 2026 CrashLens contributors · Not legal advice · Runs locally
        </p>
      </div>
    </footer>
  )
}
