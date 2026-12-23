import { asset } from '../lib/asset'
import { usePageMeta } from '../lib/pageMeta'
import { REPO_URL } from './SiteFooter'
import { RoadHero } from './road/RoadHero'
import { RoadSamples } from './road/RoadSamples'

/** Where the full measurement results live (docs/results.md, split out of the README). */
export const RESULTS_URL = `${REPO_URL}/blob/main/docs/results.md`

/** Block 3: the same frame of the red-light sample three ways, all real output (backend/scripts/how_it_works_frames.py
 * and a screenshot of the viewer at the same moment). */
const FRAMES = [
  { src: 'landing/how/recorded.jpg', title: 'As recorded',
    alt: 'A frame of the red-light sample from the dashcam: an intersection ahead, a white van entering from the left',
    text: 'One frame from the dashcam, 4.4 seconds in. The video is all CrashLens gets.' },
  { src: 'landing/how/marked.jpg', title: 'Measured',
    alt: 'The same frame with two yellow lane lines through four clicked points, and a box around the van',
    text: 'Four clicks on the lane and its standard width give the scale. The box is car B where the tracker found it.' },
  { src: 'landing/how/scene.jpg', title: 'Rebuilt in 3D',
    alt: 'The same moment as a 3D scene from driver A’s seat: the intersection, its lights, and car B entering from the left',
    text: 'The same moment rebuilt from those measurements. The positions and speeds are then checked against Texas law.' },
] as const

export function Landing() {
  usePageMeta('CrashLens', 'CrashLens turns one dashcam video into a 3D reconstruction and checks it against Texas traffic law.')
  return (
    <main className="font-road text-road-ink">
      <RoadHero />
      <RoadSamples />

      <section aria-label="How it works" id="how-it-works" className="scroll-mt-20 py-16 lg:py-20">
        <div className="mx-auto max-w-[1200px] px-4 lg:px-8">
          <h2 className="road-title">How it works</h2>
          <div className="mt-6 grid gap-8 md:grid-cols-3">
            {FRAMES.map((f) => (
              <figure key={f.title}>
                <img src={asset(f.src)} alt={f.alt} loading="lazy" width={903} height={540} className="aspect-[903/540] w-full rounded-road bg-road-asphalt object-cover" />
                <figcaption className="mt-3">
                  <span className="road-label block">{f.title}</span>
                  <span className="road-small mt-1 block text-road-ink2">{f.text}</span>
                </figcaption>
              </figure>
            ))}
          </div>
          <p className="road-small mt-6 text-road-ink2">
            <a href="?page=how-it-works" className="road-focus text-road-ink underline underline-offset-4">The full method, limits and questions</a>
          </p>
        </div>
      </section>

      <section aria-label="How accurate it is" id="accuracy" className="scroll-mt-20 border-t border-road-line py-16 lg:py-20">
        <div className="mx-auto max-w-[1200px] px-4 lg:px-8">
          <h2 className="road-title">How accurate it is</h2>
          <p className="road-body mt-4 max-w-3xl">
            With lane corners clicked by hand, the camera car&apos;s speed is typically off by about 16 %. With corners found
            automatically it&apos;s 20 to 36 %. Those clicks were simulated from map data on real driving video. On 3,200
            rendered crashes, CrashLens gave no verdict when the evidence was weak, which was most of the time (2,461
            trials), and named the wrong driver in 6.{' '}
            <a href={RESULTS_URL} className="road-focus underline underline-offset-4">Full results</a>
          </p>
        </div>
      </section>
    </main>
  )
}
