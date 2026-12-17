import { useEffect, useRef } from 'react'
import { usePageMeta } from '../lib/pageMeta'
import { Eyebrow } from './ui'
import { UploadScreen } from './UploadScreen'
import { RunLocally } from './RunLocally'
import { STATIC } from '../lib/asset'

/** The upload flow's first page: the video, the crash, the camera car (three numbered steps), then earlier cases. */
export function AnalyzePage({ initialFile, onUploaded, onOpen }: {
  initialFile: File | null; onUploaded: (id: string) => void; onOpen: (id: string) => void
}) {
  const heading = useRef<HTMLHeadingElement>(null)
  usePageMeta('Analyze a video', 'Upload one dashcam clip, describe the crash and the camera car; the analysis runs on this computer.')
  useEffect(() => { heading.current?.focus() }, [])
  if (STATIC) return <RunLocally heading={heading} />
  return (
    <main className="mx-auto max-w-3xl px-4 pb-16 pt-12 lg:px-8">
      <Eyebrow>Analyze a video</Eyebrow>
      <h1 ref={heading} tabIndex={-1} className="h-page mt-3 focus:outline-none">Bring one dashcam clip.</h1>
      <p className="mb-8 mt-3 text-slate-500">
        Three short steps. Only the video is required; the other answers have sensible defaults. The video stays on this computer.
      </p>
      <UploadScreen key={initialFile ? `${initialFile.name}-${initialFile.size}` : 'empty'} initialFile={initialFile}
                    onUploaded={onUploaded} onOpen={onOpen} />
    </main>
  )
}
