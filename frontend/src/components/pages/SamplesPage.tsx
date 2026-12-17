import { usePageMeta } from '../../lib/pageMeta'
import { Eyebrow } from '../ui'
import { SampleViewer } from '../viewer/SampleViewer'

/** ?page=samples: the sample viewer on its own page. */
export function SamplesPage() {
  usePageMeta('Samples', 'Sample cases: the footage, CrashLens’s 3D reconstruction of it, the two side by side, and how close the reconstruction gets to the truth.')
  return (
    <main className="mx-auto max-w-[1200px] px-4 pb-24 pt-12 lg:px-8">
      <Eyebrow>Samples</Eyebrow>
      <h1 className="h-page mt-3">Samples</h1>
      <p className="mt-4 max-w-3xl text-slate-500">
        The synthetic samples are crashes rendered in Blender, so the truth is known: Truth draws where the other car really
        was over CrashLens’s reconstruction, with the measured error. Each was reconstructed from its video by the same
        pipeline you’d use, from simulated calibration clicks. Real footage appears only when you run CrashLens locally.
      </p>
      <div className="mt-10"><SampleViewer deepLink /></div>
    </main>
  )
}
