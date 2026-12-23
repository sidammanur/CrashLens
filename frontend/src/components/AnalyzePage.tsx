import { useEffect, useRef } from 'react'
import { usePageMeta } from '../lib/pageMeta'
import { UploadScreen } from './UploadScreen'
import { RunLocally } from './RunLocally'
import { STATIC } from '../lib/asset'

/** The upload flow's first page: a drop area, then the questions two or three at a time, then earlier cases. */
export function AnalyzePage({ initialFile, onUploaded, onOpen }: {
  initialFile: File | null; onUploaded: (id: string) => void; onOpen: (id: string) => void
}) {
  const heading = useRef<HTMLHeadingElement>(null)
  usePageMeta('Analyze a video', 'Upload one dashcam clip, describe the crash and the camera car; the analysis runs on this computer.')
  useEffect(() => { heading.current?.focus() }, [])
  if (STATIC) return <RunLocally heading={heading} />
  return (
    <main className="mx-auto max-w-3xl px-4 pb-16 pt-12 font-road lg:px-8">
      <h1 ref={heading} tabIndex={-1} className="h-page focus:outline-none">Analyze a video</h1>
      <p className="road-body mb-8 mt-3 text-road-ink2">The video stays on this computer.</p>
      <UploadScreen key={initialFile ? `${initialFile.name}-${initialFile.size}` : 'empty'} initialFile={initialFile}
                    onUploaded={onUploaded} onOpen={onOpen} />
    </main>
  )
}
