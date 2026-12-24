import { usePageMeta } from '../../lib/pageMeta'
import { RoadSamples } from '../road/RoadSamples'

/** ?page=samples: the landing's sample viewer on its own page (Truth is in its Options). */
export function SamplesPage() {
  usePageMeta('Samples', 'Sample cases: the footage, CrashLens’s 3D reconstruction of it, the two side by side, and where the other car really was.')
  return <main><RoadSamples asPage /></main>
}
