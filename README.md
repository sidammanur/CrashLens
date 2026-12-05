# CrashLens

Turns a dashcam clip into a 3D crash replay and a fault split where every percentage point traces to a measured
fact and a Texas traffic statute, with a live dispute flow. Engineering project; spec: `CrashLensPlan.pdf`.

<!-- [demo GIF]  [Watch the 90 s demo](link)  [CI badge] : add once the demo video is recorded and CI has run -->

> An evidence summary, not legal advice or an official fault determination.

## What it does

- **Reconstructs the crash in 3D** from a single dashcam video: four clicks on one lane give a ground-plane
  homography, and the pipeline recovers both vehicles' paths and speeds in metres.
- **Assigns fault with rules, not a black box:** measured facts (speed, light state at the stop line, left turn,
  time-to-collision, following gap) go through a deterministic rule set citing Texas statutes. No evidence for a
  primary violation means "insufficient evidence", never a made-up 50/50.
- **Lets you dispute it:** challenge any fact and the split is recomputed live, with an uncertainty range.

## How it works

| # | Stage | What happens |
|---|---|---|
| 1 | Ingest | SHA-256 evidence hash; impact time from the camera jolt; recordings over 45 s are cropped to the crash |
| 2 | Frames | 10 fps frames around the impact; hood/dashboard rows masked out |
| 3 | Detection | YOLO11 + ByteTrack for vehicles, traffic lights and stop signs; light colour read from the lit lamp |
| 4 | Reconstruction | Homography, camera height and focal length; own speed from lane markings sliding past (line-scan speedometer) with optical-flow fallback; Kalman + RTS smoothing; impact typed from footprint contact |
| 5 | Facts | Each fact carries a confidence and the method that produced it |
| 6 | Fault | `backend/crashlens/fault/rules.yaml` → split, uncertainty band, rule cards, disputes |

```mermaid
flowchart LR
    V[Dashcam video] --> I[1 Ingest<br/>SHA-256, jolt scan,<br/>crop long clips]
    I --> F[2 Frames<br/>10 fps around impact,<br/>hood mask]
    F --> D[3 Detection<br/>YOLO11 + ByteTrack,<br/>light colour]
    D --> C{{User: 4 lane corners<br/>+ tap other car}}
    C --> R[4 Reconstruction<br/>homography, own-motion,<br/>Kalman/RTS, impact]
    R --> X[5 Facts<br/>value + confidence<br/>+ method]
    X --> K[6 Fault rules<br/>rules.yaml, Texas statutes]
    K --> O[Split + range,<br/>rule cards, disputes]
    R --> S[(scene.json)]
    S --> W[3D replay<br/>three.js / Blender]
    O -. dispute a fact .-> K
```

A Blender renderer (`blender/`) produces a realistic replay on request.

**Pixels to metres.** A flat-road homography from the four lane corners maps the *bottom centre* of each
vehicle box (where the tyres meet the road) to the ground plane. Depth error grows with distance squared, so
facts only use samples the tracker is confident about.

## Results

### Synthetic (measured)

Measured on **3 synthetic rendered clips** (left turn, red light, rear-end; `samples/`), each scored with 3
click-noise seeds per noise level, so 9 runs per row. These are clean Blender renders with exact ground truth,
**not real-world accuracy**: no rain, glare, night, blur, rolling shutter, compression or lens distortion.

Source: `results/eval_synthetic_noise{1.5,3}_seed{1,2,3}_71fd770.json` (`make eval-sweep`, commit `71fd770`; identical figures at `0c7ea29`, `fe83292`, `f772f59` and `67a0ae7`,
Apple M5, 24 GB, macOS 26.6.2). Every eval reports the wrong-driver count, which must stay 0: it is 0/18. Since `ed121b8`
facts use only measured samples and short (<= 0.3 s) interpolated gaps; the figures did not move. An intermediate sweep
at `45aa510` gave 16/18 (two +-3 px red-light runs abstained) because the pre-detection prior parked cross traffic off
its road; fixed in `fe83292`.

| Simulated click noise | Correct verdicts | Own-speed median error per run | Own-speed MAE per run | Other-car position error, 20–40 m (median per run) |
|---|---|---|---|---|
| ±1.5 px | 9/9 (0 wrong driver) | 0.5–6.3 % (median 3.3 %) | 0.34–2.71 mph | 0.68–2.35 m |
| ±3.0 px | 9/9 (0 wrong driver) | 1.1–10.2 % (median 5.6 %) | 0.54–4.73 mph | 2.49–3.72 m |

Against the previous figures (`a9beb29`: 9/9 and 7/9, median 2.5 % / 5.1 %, worst run 6.8 % / 14.4 %): the two
abstentions at ±3 px are now correct and the worst runs improved; the median speed error rose (3.3 % / 5.6 %),
the cost of the line-scan no longer trusting far, poorly resolved paint (the fix that stopped real footage reading
false stops). Per-commit before/after sweeps: `results/eval_synthetic_*_{f94595f,3821c52,bf861bc,edcd207,781639c,bebe3d1}*`.

Position error stays around 1–3.5 m out to 40 m and jumps to 2–14 m beyond 40 m (plots:
`results/*_distance.png`). Method and per-clip detail: [samples/README.md](samples/README.md).

### Real-world (pending)

On real footage so far (no ground truth, so these are outcomes, not accuracy): a single-view rear-end dashcam
clip gives A at fault (follow_too_close), matching the uploader's own account; a TV-news composite of a centre-line
crash is refused until cropped, and once cropped with the other vehicle tapped it abstains (insufficient evidence)
because the reconstructed own speed is 45 % below the dashcam's burned-in GPS speed and the other vehicle's lateral
position is ~2 m off. No real-world accuracy number exists yet. The harness is ready (see Validation): own-speed error against KITTI
raw GPS/IMU and against an OBD-II speed log. Results will be written to `results/` with the git SHA they came
from. Until then, treat the synthetic numbers as an upper bound on accuracy.

The development real clips are not in this repo (no redistribution rights, see
[samples/README.md](samples/README.md)); their results were hand-checked, not measured.

## Validation

| Command | Ground truth | Output |
|---|---|---|
| `make eval` | 3 rendered clips with exact kinematics | `results/eval_synthetic_<sha>.{json,md}` + error-vs-distance plot |
| `make kitti-download ARGS=--accept-license` then `make eval-kitti` | KITTI raw OXTS (GPS/IMU) forward speed | `results/eval_kitti_<sha>.{json,md}` |
| `make eval-obd` | Your own drives with an OBD-II speed log | `results/eval_obd_<sha>.{json,md}` |

Every results file records the git SHA (a `-dirty` suffix if the tree had uncommitted changes), the command and a
machine fingerprint. Tables report MAE in mph, median % error and the worst clip with its reason, overall and split
by conditions (light, surface, road) taken from the manifests in `validation/`.

**KITTI raw** is licensed CC BY-NC-SA 3.0 (noncommercial, attribution). The data is downloaded to
`backend/data/kitti/` and never committed. Cite: A. Geiger, P. Lenz, C. Stiller, R. Urtasun, *Vision meets
Robotics: The KITTI Dataset*, IJRR 2013. The four calibration points come from KITTI's camera matrix (a 3.5 × 12 m
flat-road rectangle in front of a level camera 1.65 m up), not from painted lines, so the line-scan speed cue is
not used on KITTI. On the rendered clips the same setup measured 9.4 % and 15.9 % median own-speed error versus
4–6 % with lane-line clicks (harness self-test, not a KITTI result).

Cost of the 10 manifest drives: **8.84 GB to download** (sizes from HTTP HEAD, `make kitti-download ARGS=--dry-run`),
≈ 17.7 GB of disk with the zips kept. `make eval-kitti` caps each drive at 60 s (600 frames); one capped
KITTI-format drive took **15.9 s** on the M5 (battery power, 0.92 GB peak RSS, rendered frames repackaged at
1242×375 / 10 Hz), so the full manifest is at most ≈ 3 minutes.

**OBD-II**: record a drive with the dashcam while a passenger runs a Bluetooth OBD-II logger (drive normally;
never stage anything), analyse the clip in the app, then add it to `validation/obd_manifest.json` (copy the
`.example`). Alignment uses one event visible in both records, e.g. the moment the car starts rolling from a full
stop: `video_time = log_time - log_t_event + video_t_event`. A fixed clock offset is also supported. The alignment
is never fitted to the pipeline's own estimate (that would hide the error being measured). OBD speed is
quantised to 1 km/h, updates at 1-5 Hz and can lag by 0.1-0.5 s, which sets a floor on the measurable error.

**CARLA** (exact positions of every vehicle, so the error-vs-distance plot on realistic crashes): TODO. It needs
a Linux/Windows machine with an NVIDIA GPU and has not been set up, so there is no CARLA code in the repo yet.

## Performance

Profiled and optimised on an Apple M5 (10-core CPU, 10-core GPU, 24 GB). Every step has a hardware hypothesis,
an Amdahl's-law prediction made before measuring, the measured result, and the accuracy afterwards:
**[docs/perf-notes.md](docs/perf-notes.md)**. Every quotable number and its source: [docs/resume-numbers.md](docs/resume-numbers.md); interview questions on the perf work: [docs/interview-qa.md](docs/interview-qa.md). `make bench` (one configuration), `make bench-rr` (all, interleaved),
`make profile` (py-spy flame graph; needs sudo on macOS).

Stage-level effects, consistent across three independent run sets:

| Change | Stage speedup | Accuracy |
|---|---|---|
| YOLO on the Apple GPU (MPS) vs CPU | detection 3.9× | unchanged |
| One YOLO pass feeding ByteTrack instead of two (also fixed a double tracker update) | detection 1.6–1.9× | unchanged or better |
| Own-motion tracking at half resolution | reconstruction 1.5–1.6× | one extra abstention at ±3 px clicks |
| Core ML on the Neural Engine (FP16) | detection 1.15–1.5× | one extra abstention at ±1.5 px |
| Batched inference (4–16 frames) | slower | rejected: one 1280-px frame already fills the GPU |

End to end: ≈ 1.5–1.8×; a single number is pending a clean interleaved run (intermittent ~10 s stalls on this
machine are an open finding, see the notes). Per-stage times for every analysis go to `timings.json`.

## Run it

```bash
make setup   # Python 3.11 venv + npm install
make demo    # cached demo case: no GPU, no video processing, no API key
make dev     # real uploads, e.g. samples/left-turn/dashcam.mp4
```

Open http://localhost:5173 (API docs: http://localhost:8000/docs). In demo mode, open the case under
"Earlier cases". YOLO11s weights download to `backend/models/` on first detection. Realistic renders need
Blender 5.x (`/Applications/Blender.app` or `$CRASHLENS_BLENDER`).

## Test

```bash
make test    # backend pytest + frontend vitest (also run by GitHub Actions on every push)
make eval    # end-to-end accuracy vs ground truth on the rendered samples
```

## Limitations

Every known edge case with its severity, current tested behaviour and status: [docs/edge-cases.md](docs/edge-cases.md).

- One forward camera; the other car must be visible and on the same flat road plane.
- Daylight, dry, rendered clips only for measured accuracy; night, rain glare and heavy occlusion are untested.
- Needs visible lane markings for calibration; roads without dashes fall back to an assumed lens angle.
- Light colour is reported only when the lamp is large enough to read; otherwise "not seen".
- Texas statutes only.
- Edited or broadcast videos with several views must be cropped to the road camera (suggested automatically from
  panel edges and blurred side-fill); a top/bottom split-screen with no blur and no vertical border is not detected.
- When more than one vehicle could be the other party, the user must tap it; it is auto-selected only when exactly
  one is plausibly approaching.
- The left-of-centre rule needs the user to say the lane's left line is the centre line; passing and obstructions
  can't be seen in a two-vehicle reconstruction and only lower its confidence.
- The line-scan speed cue ignores motion slower than ~7 mph (it can't tell it from image-fixed structure); slower
  speeds come from feature tracking.
- Burned-in speed / limit overlays are read with Apple Vision (macOS only); elsewhere they are ignored.
- The camera-height prior depends on the user's vehicle type (car, SUV/pickup, box truck, semi).
- Refused for now, with a reason: rear-facing cameras, footage from a camera car that wasn't in the crash, crashes
  with a third vehicle in or near contact, and a suspected track swap near the impact that the user hasn't confirmed.
- One case is analysed at a time; others wait with a "queued" status.
- Facts use only what was measured: samples are typed measured / interpolated (gap <= 0.3 s) / assumed, and a fact
  whose window needs an assumed sample is not produced. Before a vehicle is first seen, or when the camera car's own
  motion can't be measured, the replay shows a labelled ghost on a lane-following prior; on clips where own motion
  is measured on few frames (the bridge clip: 15 of 69), fewer facts are available and verdicts are more often low
  confidence or abstentions.
- A verdict resting on one weak primary rule (evidence < 0.30) or on a fact that stops holding within 2 sigma is
  labelled low confidence with a widened range; the 0.30 threshold comes from 3 synthetic clips only.

## Layout

| Path | What |
|---|---|
| `backend/crashlens/schemas.py` | Locked JSON contracts (scene, facts, case, detections, calibration). Mirrored in `frontend/src/types.ts`. |
| `backend/crashlens/api.py` | FastAPI app |
| `backend/crashlens/pipeline/` | Stages: ingest, frames, perception, reconstruct, facts, run |
| `backend/crashlens/fault/` | Deterministic fault engine + `rules.yaml` |
| `blender/` | Procedural vehicles/road/signals; dashcam renderer, replay renderer, glTF export |
| `samples/` | Rendered dashcam clips with exact ground truth and accuracy scores |
| `backend/fixtures/demo-left-turn/` | Cached demo case (shown with `make demo`) |
| `frontend/` | React + Vite + TS + Tailwind + react-three-fiber |

## Future work

**External evidence upload (designed, not built).** Deferred: it can't be tested without real documents and it
brings personal-data handling. The design:
- An "Add evidence" button on the results page accepts a police crash report (PDF or photo), scene and damage photos,
  witness statements and a second video. Each file is hashed with SHA-256 on upload, like the main video, and listed
  in the report's evidence section with its type.
- Texas police reports (Peace Officer's Crash Report, CR-3): a structured entry form for the key fields (units and
  drivers, contributing factors, citations and statutes cited, the officer's narrative, the diagram), with field names
  and contributing-factor codes taken from TxDOT's official CR-3 documentation, not guessed. Optional local text
  extraction (the PDF's text layer, or on-device OCR of a photo) only pre-fills the form for the user to confirm.
- Each item becomes facts with source police_report / photo / witness / second_video and a confidence by type
  (second video 0.9, photo 0.7, witness 0.6, officer findings ~0.75, the user's word 0.3). A citation is evidence,
  labelled as such, not a civil fault determination. Evidence that contradicts a video fact is shown as a conflict and
  never silently overrides it; the split recalculates like a dispute, with the changes highlighted.
- Privacy: uploads stay inside the case folder, are never sent anywhere or committed, and names, addresses, dates of
  birth and licence numbers are redacted from exported reports by default.
- Tests on synthetic fixtures marked "SAMPLE: NOT A REAL REPORT": report agrees with the video, contradicts it, names
  the wrong unit, cites the camera car; an illegible upload, a wrong file type, a huge file.

**Rear-facing cameras and witness footage (refused today).** A rear camera reverses the geometry (the scene recedes
from the camera, the camera car is the one being approached); witness footage needs both drivers to be other
vehicles, with the camera car's own motion only as the viewpoint. Both are refused at upload until that is built.

**Multi-vehicle crashes (refused today).** Facts and rules are written for two drivers; a third vehicle in contact
needs per-pair facts and a split across three or more parties.

## Team and contributions

<!-- TODO: list each teammate and the stages they built; mark later solo work (validation, performance). -->

## Disclaimer

An engineering project. The fault split is not legal advice, not a substitute for an attorney, and not an
official fault determination.

## Data and licenses

The rendered samples in `samples/{left-turn,red-light,rear-end}` are generated by this repo's Blender scripts.
YOLO11 weights are from Ultralytics (AGPL-3.0) and are downloaded, not redistributed.
<!-- TODO: source and license of samples/real clips; project license once agreed with the team. -->
