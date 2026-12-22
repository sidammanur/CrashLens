import type { RefObject } from 'react'
import { Eyebrow } from './ui'
import { REPO_URL } from './SiteFooter'
import { home } from '../lib/asset'

/**
 * "Analyze a video" on the public static site (GitHub Pages). There is no server here to send a crash video to, and
 * there shouldn't be: the analysis runs on the user's own computer, so the video never leaves it.
 */
export function RunLocally({ heading }: { heading: RefObject<HTMLHeadingElement | null> }) {
  return (
    <main className="mx-auto max-w-3xl px-4 pb-16 pt-12 lg:px-8">
      <Eyebrow>Analyze a video</Eyebrow>
      <h1 ref={heading} tabIndex={-1} className="h-page mt-3 focus:outline-none">Run it on your own computer.</h1>
      <p className="mb-8 mt-3 text-slate-500">
        This site is a demo: it only shows the samples. To analyze your own dashcam clip, run CrashLens locally. The
        video stays on your computer.
      </p>
      <pre className="overflow-x-auto rounded border border-slate-800 bg-slate-900 p-4 font-mono text-sm text-slate-200">
        <code>{`git clone ${REPO_URL}.git
cd CrashLens
make setup   # Python 3.11 venv + npm install
make dev     # then open http://localhost:5173`}</code>
      </pre>
      <p className="mt-6 text-slate-500">
        Details are in the <a href={`${REPO_URL}#run-it`} className="text-accent underline-offset-4 hover:underline">README</a>.
        Or <a href={home('#samples')} className="text-accent underline-offset-4 hover:underline">look at the samples</a> first.
      </p>
    </main>
  )
}
