import validation from '../../credits/validation.json'
import { usePageMeta } from '../../lib/pageMeta'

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

/** A section title ("7. Outside evidence"): the steps are a real sequence, so they keep their numbers. */
const H = ({ children }: { children: React.ReactNode }) => <h2 className="road-title pt-6 text-slate-100">{children}</h2>
const P = ({ children }: { children: React.ReactNode }) => <p className="road-body text-slate-300">{children}</p>

/** How CrashLens works: the method, with the technical names, for curious users and reviewers. */
export function HowItWorksPage() {
  usePageMeta('How CrashLens works', 'From one dashcam clip to a fault split that cites Texas law: detection, calibration, motion, smoothing, rules and their measured accuracy.')
  return (
    <main className="mx-auto max-w-3xl space-y-12 px-4 pb-16 pt-12 lg:px-8">
      <header>
        <h1 className="road-display mb-4 text-slate-100">How CrashLens works</h1>
        <P>
          How one dashcam clip becomes a fault split that cites Texas law, all on your own computer. Every tool named here is listed
          with its license on the <a href="?page=credits" className="underline underline-offset-4">Credits</a> page.
        </P>
      </header>
      <Pipeline />

      <section className="space-y-2">
        <H>1. Detection and tracking</H>
        <P>
          Each frame (resampled to 10 per second around the impact) goes through a YOLO11 object detector pretrained on COCO, which finds
          cars, trucks, buses, motorcycles and traffic lights. ByteTrack links the boxes into tracks across frames; CrashLens then merges
          fragments of the same vehicle, drops boxes that never move with the scene (the hood, overlays), and reads each traffic light&apos;s
          color from its pixels, voting along the light&apos;s track.
        </P>
      </section>

      <section className="space-y-2">
        <H>2. Lane-line calibration and the ground plane</H>
        <P>
          You place four corners on your own lane&apos;s two lines. CrashLens snaps each corner onto the painted line (white or yellow, found
          by color and stripe shape; a corner you keep where you clicked counts half as much as one on the paint), and with the lane
          width (and either a dash cycle or an assumed lens angle) computes a homography: the mapping from image pixels to meters on a flat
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

      <section aria-label="Limits and questions" id="limits" className="scroll-mt-24 space-y-2">
        <H>Limits and questions</H>
        <P>
          CrashLens handles two vehicles, one forward-facing camera in a car that was in the crash, and Texas statutes. It checks red
          lights, stop signs, left turns, following distance, lane changes, the center line, unsafe speed and failure to avoid. A third
          vehicle in or near contact, a rear-facing camera, or footage from a car that wasn&apos;t in the crash is refused with a reason.
        </P>
        <P>
          Your video doesn&apos;t leave your computer: the analysis runs locally, uploads stay on this machine, and the fonts and 3D models
          are bundled, so opening the app contacts no outside server.
        </P>
        <P>
          The result is an evidence summary. It isn&apos;t legal advice, a substitute for an attorney, or an official fault determination.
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
            <p role="note" aria-label="Known limitation" className="road-small mt-4 rounded-road border border-slate-800 px-4 py-3 text-slate-300">{v.known_limitation}</p>
          )}
          </div>
        )}
      </section>
    </main>
  )
}
