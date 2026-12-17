import validation from '../../credits/validation.json'
import { usePageMeta } from '../../lib/pageMeta'
import { SectionMarker } from '../system'

type Entry = { label: string; value: string; source: string }
const v = validation as unknown as { status: string; entries: Entry[]; known_limitation?: string }

const STEPS: [string, string][] = [
  ['Detect', 'YOLO11'],
  ['Track', 'ByteTrack'],
  ['Calibrate', 'homography'],
  ['Measure', 'ground plane'],
  ['Smooth', 'Kalman + RTS'],
  ['Judge', 'rules engine'],
]

/** One-row pipeline diagram (inline SVG): from video to verdict. */
function Pipeline() {
  const w = 150
  return (
    <svg viewBox={`0 0 ${STEPS.length * w} 90`} role="img" aria-label="Pipeline: detect, track, calibrate, measure, smooth, judge"
         className="w-full max-w-4xl text-slate-200">
      {STEPS.map(([name, tool], i) => (
        <g key={name} transform={`translate(${i * w},0)`}>
          <rect x={6} y={14} width={w - 30} height={60} rx={6} fill="none" stroke="currentColor" strokeOpacity={0.5} />
          <text x={(w - 24) / 2 + 3} y={40} textAnchor="middle" fontSize={15} fontWeight={600} fill="currentColor">{name}</text>
          <text x={(w - 24) / 2 + 3} y={60} textAnchor="middle" fontSize={11} fill="currentColor" fillOpacity={0.7}>{tool}</text>
          {i < STEPS.length - 1 && <path d={`M${w - 22} 44 h14 m-5 -5 l5 5 l-5 5`} fill="none" stroke="#0b6560" strokeWidth={2} />}
        </g>
      ))}
    </svg>
  )
}

/** A section title ("7. Outside evidence"): the numbered mono marker (// 07 · OUTSIDE EVIDENCE), then the serif title. */
const H = ({ children }: { children: React.ReactNode }) => {
  const text = String(children)
  const m = text.match(/^(\d+)\. (.*)$/)
  const n = m ? Number(m[1]) : 0
  const title = m ? m[2] : text
  return (
    <div className="pt-8">
      <SectionMarker n={n} label={title} />
      <h2 className="mt-6 font-serif text-3xl font-normal text-slate-100">{title}</h2>
    </div>
  )
}
const P = ({ children }: { children: React.ReactNode }) => <p className="text-sm leading-relaxed text-slate-300">{children}</p>

/** How CrashLens works: the method, with the technical names, for curious users and reviewers. */
export function HowItWorksPage() {
  usePageMeta('How CrashLens works', 'From one dashcam clip to a fault split that cites Texas law: detection, calibration, motion, smoothing, rules and their measured accuracy.')
  return (
    <main className="mx-auto max-w-3xl space-y-12 px-4 pb-16 pt-12 lg:px-8">
      <header>
        <p className="eyebrow">How it works</p>
        <h1 className="h-section mt-4">From one video <span className="accent-italic">to a cited answer.</span></h1>
        <P>
          From one dashcam clip to a fault split that cites Texas law, entirely on your own computer. Every tool named here is listed
          with its license on the <a href="?page=credits" className="text-amber-300 underline">Credits &amp; licenses</a> page.
        </P>
      </header>
      <Pipeline />

      <section className="space-y-2">
        <H>1. Detection and tracking</H>
        <P>
          Each frame (resampled to 10 per second around the impact) goes through a YOLO11 object detector pretrained on COCO, which finds
          cars, trucks, buses, motorcycles and traffic lights. ByteTrack links the boxes into tracks across frames; CrashLens then merges
          fragments of the same vehicle, drops boxes that never move with the scene (the hood, overlays), and reads each traffic light&apos;s
          colour from its pixels, voting along the light&apos;s track.
        </P>
      </section>

      <section className="space-y-2">
        <H>2. Lane-line calibration and the ground plane</H>
        <P>
          You place four corners on your own lane&apos;s two lines. CrashLens snaps each corner onto the painted line (white or yellow, found
          by colour and stripe shape; a corner you keep where you clicked counts half as much as one on the paint), and with the lane
          width (and either a dash cycle or an assumed lens angle) computes a homography: the mapping from image pixels to metres on a flat
          road. From it the camera&apos;s focal length, height and tilt are recovered, and checked against what is plausible for your
          vehicle type. A vehicle&apos;s position is the point where the bottom of its box meets the road, pushed back to its center by half
          its length.
        </P>
      </section>

      <section className="space-y-2">
        <H>3. Motion estimation</H>
        <P>
          Your own car&apos;s motion comes from the road itself: road texture is followed from frame to frame in the ground-plane image
          (feature tracking with a bird&apos;s-eye alignment fallback), and painted lane dashes give an independent speedometer. Integrating
          those steps gives your car&apos;s path; the other vehicle&apos;s measured positions are placed in the same world frame.
        </P>
      </section>

      <section className="space-y-2">
        <H>4. Smoothing</H>
        <P>
          Each path is smoothed with a constant-velocity Kalman filter and a Rauch-Tung-Striebel (RTS) smoother, which also yields speeds
          and a position uncertainty for every moment. Every sample is labelled measured, filled in over a short gap (≤ 0.3 s), assumed
          (not visible), or unreliable (physically implausible for the vehicle&apos;s type: too fast, or speeding up or braking harder than
          it can). Only measured and filled-in samples decide a fact; the replay shows the others, labelled as such.
        </P>
      </section>

      <section className="space-y-2">
        <H>5. The rules engine</H>
        <P>
          From the paths CrashLens extracts facts (speed over the limit, the light on entry, a left turn and how far away the oncoming
          vehicle was, following distance, lane changes, the center line, whether a driver could have stopped). A declarative rule file maps
          facts to Texas Transportation Code sections; each rule that holds adds a weighted contribution against a driver, and the split
          follows Texas proportionate responsibility (Civ. Prac. &amp; Rem. Code § 33.001). Every fact can be disputed, and the verdict
          recomputes immediately without overwriting what the video measured.
        </P>
      </section>

      <section className="space-y-2">
        <H>6. Uncertainty and abstention</H>
        <P>
          Each deciding fact is re-tested at one and two standard deviations of its own measurement error. If the outcome changes, the
          split&apos;s range widens and the verdict is labelled low confidence; if no rule holds, CrashLens says there is insufficient
          evidence instead of guessing. Outside evidence (a police report, photos, a witness) adds context but never silently overrides the
          video.
        </P>
      </section>

      <section id="evidence" className="scroll-mt-24 space-y-2">
        <H>7. Outside evidence</H>
        <P>
          A police crash report (Texas CR-3 fields), photos of damage, signs or the road, witness statements, a second video or other
          documents can be added to a case. Each file is fingerprinted (SHA-256) when it arrives and stays on this computer. Annotated
          evidence fills in what the video can&apos;t see, corroborates it, or is shown as a conflict with both values side by side; it
          never silently overrides what the video measured, and every fact it supports says so.
        </P>
      </section>

      <section aria-label="Validation" className="space-y-2">
        <H>8. Validation</H>
        <P>
          No public dataset pairs crash video with fault outcomes, so the two halves are tested separately: measurement accuracy on real
          driving data with ground truth, and the fault logic on synthetic crashes, also with the real-world measurement error injected.
        </P>
        {v.status === 'pending' || v.entries.length === 0 ? (
          <p className="text-sm text-slate-400">The real-world results are being measured; they appear here once the runs are complete.</p>
        ) : (
          <div className="overflow-x-auto">
          <table className="w-full table-fixed text-left text-sm">
            <tbody>
              {v.entries.map((e) => (
                <tr key={e.label} className="border-t border-slate-800 align-top">
                  <td className="w-2/5 py-2 pr-3 text-slate-300">{e.label}</td>
                  <td className="w-1/5 py-2 pr-3 font-mono">{e.value}</td>
                  <td className="break-all py-2 text-xs text-slate-500">{e.source}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {v.known_limitation && (
            <p role="note" aria-label="Known limitation" className="mt-4 rounded-lg bg-warn-soft px-4 py-3 text-sm text-warn-ink">{v.known_limitation}</p>
          )}
          </div>
        )}
      </section>
    </main>
  )
}
