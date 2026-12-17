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
- **Knows what each vehicle is:** compact/sedan, SUV, pickup, van, box truck, semi tractor, semi with trailer, bus or
  motorcycle sets the vehicle's footprint, the camera-height prior (a truck cab camera can sit ~4 m up), braking
  for the stopping distance, and its 3D model. A's type is asked at upload; B's is suggested from the detector and
  the user confirms or changes it. Changing a type later re-runs only what depends on it.
- **Takes outside evidence without letting it overrule the video:** a police crash report (Texas CR-3 fields),
  photos (damage, signs, road condition), witness statements, a second video or other documents. Annotated evidence
  fills what the video can't see, corroborates it, or is shown as a conflict with both values; uploads stay on this
  machine.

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

**Vehicle types.** One config, `backend/crashlens/vehicle_types.yaml`, defines each type's length, width, height,
ground-contact-to-centre offset, camera-height prior, braking range and 3D model, each value with its source or a
stated assumption. Heavy vehicles brake less hard, and a stopping-distance answer that flips inside the type's braking
range loses confidence. A semi with trailer is one rectangle; when it turns, facts using its footprint or rear
position lose confidence and the report says why. The Texas statutes the rules encode were checked for type-specific
provisions (`fault/statutes/tx_transp_vehicle_types.md`): none changes a rule.

**Outside evidence.** Each file is hashed (SHA-256) and stamped when it arrives, typed by content (PDF, JPEG, PNG,
HEIC, kept as uploaded and converted to JPEG for display; MP4/MOV for a second video), with size limits per file and
per case. Nothing is interpreted automatically: the user annotates.
- Photos: damage clicked on a car diagram (corroborates or contradicts the video's contact point), signs and signals
  and the approach they govern (fills signage the dashcam couldn't see, such as a posted limit), road condition
  (feeds the stopping-distance friction). EXIF time is shown next to the crash time and flagged beyond 24 h.
- Police report: a form on the Texas Peace Officer's Crash Report (CR-3), with the field names from TxDOT's CR-100
  instructions and the code lists from the CR-3 code sheet (4/1/2023). Units are mapped to A and B by the user. The
  report's text (PDF text layer or on-device OCR) can pre-fill the form; every field is confirmed by the user.
- Witness statements: where they were, what they saw, which vehicle did what, and the full text.

Evidence facts carry their source and a confidence (officer's finding 0.75, citation 0.8, photo 0.7, witness 0.6).
They fire a rule only where the video can't judge it, and every such rule card says "based on police report, not
measured from video" (a citation adds "a citation is not a civil fault finding"). Where the video measured
otherwise, the evidence is a conflict with both values; the video's value stays unless the user disputes it with
that evidence. Evidence alone never gives a confident split: the range then spans 50% and the verdict is low
confidence. The exported report lists every item with its hash; personal data (names, dates of birth, addresses,
licence, plate and citation numbers) is redacted by default, and exported photos never carry EXIF or GPS.

**Pixels to metres.** A flat-road homography from the four lane corners maps the *bottom centre* of each
vehicle box (where the tyres meet the road) to the ground plane. Depth error grows with distance squared, so
facts only use samples the tracker is confident about.

## Results

### Synthetic rendered clips (end to end)

**3 Blender-rendered clips** (left turn, red light, rear-end; `samples/`), each with 3 click-noise seeds per noise
level, so 9 runs per row. Clean renders with exact ground truth, **not real-world accuracy**.

Source: `results/eval_synthetic_noise{1.5,3}_seed{1,2,3}_1c85db0.json` (`make eval-sweep` at `1c85db0`, 2026-12-13,
Apple M5, 24 GB, macOS 26.6.2). The fault rules now need every numeric fact to hold by 2 sigma of the *measured* error
for the case's calibration source (see "Rule margins" below), so the clips abstain more often than before (18/18
correct at `d0f7b0b`): the measured error of clicked calibration on real roads is far larger than on these renders.

| Simulated click noise | Correct | Abstained | Wrong driver | Own-speed median error per run | Own-speed MAE per run |
|---|---|---|---|---|---|
| ±1.5 px | 5/9 | 4/9 | **0** | 1.0–7.1 % (median 3.6 %) | 0.80–3.33 mph |
| ±3.0 px | 3/9 | 6/9 | **0** | 1.4–14.8 % (median 8.5 %) | 0.86–5.75 mph |

By clip: red light correct in 5/6 runs (1 abstained), left turn 3/6 (3 abstained), rear-end 0/6 (6 abstained). The red-light
abstention (±3 px, seed 3) is the physical-plausibility check (`b62844b`, `1c85db0`): with those clicks B's track swings
to 102 mph and 31.7 m/s² (over 3 g), impossible for its type, so those samples are unreliable and B's light fact is not
made (it was correct at `42ace88` on that implausible track). Against `430071b`
(8 correct, 10 abstained, 0 wrong driver), the colour-and-shape corner snapping (`c400a87`, fixed in `23d4ab2`) gains one
left-turn verdict but makes the own speed on these renders worse (median per run 3.6 % vs 3.3 % at ±1.5 px, 8.5 % vs
5.6 % at ±3 px): the lower, noise-relative paint bar lets corners snap on these clean renders where they used to stay
where clicked. The other car's position error at 20–40 m is 1.49, 2.60 and 0.82 m (median per seed at ±1.5 px; was
1.49, 2.50 and 0.68 m). `make eval` (±1.5 px, seed 1): 1 correct, 2 abstained, 0 wrong driver.

### Real-world measurement accuracy (held out)

Only the held-out sets are reported: **KITTI tracking TEST** (11 sequences fixed before any tuning,
`validation/kitti_split.json`) and **Argoverse 2 sensor val** (25 logs, never tuned on). Modes:

- **oracle**: the dataset's true camera calibration (an upper bound on what the reconstruction can do);
- **ideal clicks** (AV2 only): the four calibration corners a perfect user would place, projected from the HD map's
  lane boundaries, with ±3 px user-like jitter (the clicked-calibration error model the fault rules use);
- **realistic**: corners placed automatically on painted lines, with the app's lane width and camera-type lens prior;
- **low confidence**: one side of the lane is a curb or road edge.

Own speed: median error per analysis frame. Position: median error of the other vehicles at 10–20 m. Counts in brackets.

| Dataset · mode | Seqs | Own-speed median error | Along the road, 10–20 m | Across the road, 10–20 m | Lane accuracy | File |
|---|---|---|---|---|---|---|
| KITTI-TEST · oracle | 11 | 12.9 % (4,151) | 1.53 m (1,316) | 0.47 m | 0.81 | `real_kitti_test_42ace88` |
| KITTI-TEST · realistic | 9 | 20.4 % (3,987) | 2.91 m (1,280) | 0.50 m | 0.81 | same |
| AV2 · oracle | 25 | 13.0 % (3,768) | 0.78 m (1,980) | 0.30 m | 0.91 | `real_av2_42ace88` |
| AV2 · ideal clicks ±3 px, painted lines | 12 | 16.2 % (1,828) | 1.75 m (1,669) | 0.59 m | 0.77 | `real_av2_ideal_jitter3_42ace88` |
| AV2 · ideal clicks ±3 px, curb side | 10 | 30.5 % (1,492) | 2.92 m (412) | 0.70 m | 0.57 | same |
| AV2 · realistic, painted lines | 11 | 36.4 % (1,679) | 2.24 m (1,071) | 0.74 m | 0.79 | `real_av2_42ace88` |
| AV2 · realistic, low confidence | 13 | 33.1 % (1,939) | 3.12 m (1,043) | 0.83 m | 0.55 | same |

Self-calibration is the main error source: with the true calibration the own-speed error is ~13 % on both datasets;
with corners placed automatically it is 20–36 %. Degraded copies of KITTI-TEST (heavy H.264, down-scaling, barrel
distortion, half frame rate, motion blur) are in the same results file.

Corner snapping finds paint by colour (yellow) and stripe shape against a noise-relative contrast bar (`c400a87`).
Against the previous runs (`1229a02`, `fd5fb0e`, `fbe51b7`): KITTI-TEST realistic improved from 29.5 % to 20.4 % own
speed and 3.82 to 2.91 m along the road (corners on paint 35/36, was 34/36); on AV2 the finder now uses paint in 11 of
25 logs (was 7) and fails to calibrate 1 (was 3), with own speed 36.4 % (was 38.9 %) but 2.24 m along the road (was
1.66 m on the 7 logs then); ideal clicks are essentially unchanged (16.2 % vs 15.7 %, 1.75 m vs 1.81 m). The fault
layer's error models still come from the earlier pairs files (`kitti_test_1229a02`, `av2_ideal_jitter3_fbe51b7`) and
were not regenerated.

### Fault layer

**No public dataset pairs crash video with fault outcomes, so the fault layer is validated synthetically, on top of
real measured error.** 17 rendered crash scenarios (`samples/` and `samples/expanded/`: every rule, the camera car
and the other driver at fault, borderline and near-miss variants) go through the real pipeline once; then 200 times
per level, the measured error of a calibration source (bias per sequence varying with distance, plus frame-to-frame
noise; "harsh" lets the bias jump at distance-band edges) is injected into the reconstruction and the verdict
re-derived. 16 of 17 scenarios ran: in the stop-sign scenario the other car is outside the camera's view until the
last ~0.2 s, so the app asks for a tap and there is no frame to tap on (correct behaviour, no result).

Source: `results/fault_noise_45e2753.json` (`make eval-fault-noise`, 200 trials per scenario and level, 3,200 per row),
pinned row for row by `backend/tests/snapshots/fault_noise_rows.json` (`make check-harness`). It is identical on all
153 rows to a run at `23d4ab2`: the figures changed with `c400a87` (corners snapped onto the paint by colour and
shape), and the earlier published run (`fault_noise_fb8a29b`, 9 wrong driver with clicked calibration) predates it
(`docs/harness-drift-20261217.md`).
Clicked = the clicked-calibration error (AV2 ideal clicks ±3 px); auto = automatic corners (KITTI-TEST realistic).

| Calibration source · noise | Correct | Abstained | Wrong driver |
|---|---|---|---|
| Clicked · smooth 1× | 733 | 2,461 | **6 (0.19 %)** |
| Clicked · harsh 1× | 711 | 2,479 | 10 (0.31 %) |
| Clicked · smooth 2× | 748 | 2,413 | 39 |
| Auto · smooth 1× | 581 | 2,589 | **30 (0.94 %)** |
| Auto · harsh 1× | 559 | 2,594 | 47 (1.47 %) |
| Auto · smooth 2× | 526 | 2,625 | 49 |
| Oracle (true calibration) · 1× | 604 | 2,595 | 1 |
| Low-confidence corners · smooth 1× | 568 | 2,625 | 7 |

### Known limitation

In rear-end scenarios the car ahead is sometimes wrongly charged with an unsafe lane change: up to 10 of 200 trials
at 1× noise (`rear-end`, clicked calibration, harsh) and up to 16 of 200 at 2× (`rear-end`, clicked, smooth). None
of these is labelled low confidence. With automatic corners, a camera-car left turn can credit a red light to the
oncoming car (up to 43 of 200 at 2×, `left-turn-camera-car`), always labelled low confidence. Fixing the rear-end
charge is P0 in `docs/tracking-after-main.md`; why the published rate changed from 9 to 6 is in `CHANGELOG.md`.

The remaining wrong-driver cases are a documented limitation (see Limitations): rear-ends where measured noise makes
the car ahead look as if it had just cut in (unsafe lane change charged to it), and, with automatic corners, a
camera-car left turn whose own turn isn't recovered, so a red light seen after the turn is credited to the oncoming
car. Abstentions dominate: the measured error leaves most facts too close to their thresholds to decide.
Labelled low confidence in the UI: 0 of the 6 clicked and 27 of the 30 automatic-corner wrong-driver trials (smooth
1×); and 396 of the 733 clicked correct verdicts.

**Rule margins (audit).** Before: no numeric rule had a margin from measured error; only the centre-line rule was
re-tested at ±1/±2 sigma, with the track's own sigma. Now every numeric condition (stop speed, time-to-collision,
following gap, stopping margin, distance over the centre line, lane-change gap, speed over the limit) must hold by
2 sigma of the measured error for the case's calibration source, and all are in the ±1/±2 sigma re-test. Categorical
facts (light colour, impact type) have no margin. Logic fixes the noise test found: the lane-change fact fired on
world-coordinate drift with no margin (now 2 sigma plus the calibration bias's drift with distance); who is following
now comes from the forward camera (a car it sees is ahead); a following gap needs both cars in the same lane; a lane
change before a rear-end only charges the car that changed lanes if it entered the other's lane within the other
driver's avoidance time; a light counts only for the approach it governs. Lane-relative facts from the lane paint are
built but off: on Argoverse 2 the paint was found on only 3.7 % of frames (fewer than 200 samples per distance band,
`results/lanepos_error_av2_9edc340-dirty.md`), not enough to measure their error.

## Validation

| Command | Ground truth | Output |
|---|---|---|
| `make eval` | 3 rendered clips with exact kinematics | `results/eval_synthetic_<sha>.{json,md}` + error-vs-distance plot |
| `make kitti-download ARGS=--accept-license` then `make eval-kitti-raw` | KITTI raw OXTS (GPS/IMU) forward speed | `results/eval_kitti_<sha>.{json,md}` |
| `make kitti-download ARGS="--accept-license --tracking"` then `make eval-kitti` | KITTI tracking: own speed, other vehicles' position, speed and lane vs 3D labels; oracle vs realistic calibration; dashcam degradations | `results/real_kitti_<sha>.{json,md}` |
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

**KITTI tracking benchmark** (`make eval-kitti`): the 21 training sequences, with 3D labels of the other vehicles and
each sequence's OXTS GPS/IMU record (the raw drives' records for those frames, shipped as `data_tracking_oxts.zip`).
Same licence, CC BY-NC-SA 3.0 (https://creativecommons.org/licenses/by-nc-sa/3.0/): non-commercial use with
attribution; anything redistributed that is built from the data must carry the same licence. CrashLens redistributes
none of it (`backend/data/` is gitignored, degraded videos are made in a temporary folder and removed); committed
results are aggregate statistics and plots, which must not be used in commercial material. Cite: A. Geiger, P. Lenz,
R. Urtasun, *Are we ready for Autonomous Driving? The KITTI Vision Benchmark Suite*, CVPR 2012, and the IJRR 2013
paper above. Argoverse 2 and nuScenes are not used; Waymo Open is excluded (its licence rules out
litigation-directed use).

Cost of the 10 manifest drives: **8.84 GB to download** (sizes from HTTP HEAD, `make kitti-download ARGS=--dry-run`),
≈ 17.7 GB of disk with the zips kept. `make eval-kitti-raw` caps each drive at 60 s (600 frames); one capped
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

- **Self-calibration is the main error source.** With the true camera calibration the own speed is ~13 % off on KITTI
  and Argoverse 2; with corners placed automatically, 20–36 %; with the user's clicks on painted lines (AV2 ideal
  clicks ±3 px) ~16 %. Margins follow the calibration source, so poor calibrations mostly abstain.
- **Known wrong-driver rate under measured noise** (`results/fault_noise_45e2753.json`, 16 synthetic scenarios ×
  200 trials; see [Known limitation](#known-limitation)): 0.19 % with clicked calibration, 0.94 % with automatic
  corners (smooth noise, 1×). Where: (a) rear-ends
  (`rear-end`, `-weave`, `-drift`, `-longer-gap`): world-coordinate noise makes the car ahead appear to leave and
  re-enter the camera car's lane just before the impact, and the unsafe-lane-change rule charges it; the lane-paint
  position that would reject this is built but off (paint found on 3.7 % of Argoverse 2 frames, too few to measure
  its error). (b) `left-turn-camera-car` with automatic corners: the camera car's own turn isn't recovered (its
  heading stays straight), so a red light it sees after turning is credited to the oncoming car. How the app words
  these: a lane change from world coordinates is shown with lower confidence (x0.7) and the method "lateral move > 60% of a
  lane by 2 sigma in world coordinates (no lane paint: lower confidence)"; the oncoming car's light is shown as "inferred from A's light: same
  phase on the same axis, opposite across" with confidence 0.55 (a light read directly gets 0.55–0.95). A light
  inferred this way is never firm on its own: when it is the only violation charged to a driver, the verdict is
  labelled low confidence, its range reaches 50 %, and the app says "Driver B's light wasn't seen in the video: it was
  worked out from driver A's light, and oncoming traffic can run on a different phase (for example a protected left
  arrow)." Measured (`fault_noise_45e2753`, all levels): every `left-turn-camera-car` wrong-driver trial is labelled low
  confidence with that reason (27/27 auto smooth 1×, 38/38 harsh, 43/43 smooth 2×, 1/1 oracle). None of the rear-end
  wrong-driver trials is (0 of 6 clicked, 0 of 3 auto, smooth 1×): those read as a normal-confidence verdict with the
  lane change listed at lower fact confidence. That is the residual risk: 0.19 % (clicked, 6/3,200) and 0.09 % (auto,
  3/3,200) of trials give a wrong driver without a low-confidence label.
- **Texas statutes only; two vehicles only** (a third vehicle in or near contact is refused); **one forward-facing
  camera in an involved vehicle** (rear-facing cameras and bystander footage are refused).

- One forward camera; the other car must be visible and on the same flat road plane.
- Daylight, dry, rendered clips only for measured accuracy; night, rain glare and heavy occlusion are untested.
- Needs visible lane markings for calibration; roads without dashes fall back to an assumed lens angle.
- Light colour is reported only when the lamp is large enough to read; otherwise "not seen".
- Edited or broadcast videos with several views must be cropped to the road camera (suggested automatically from
  panel edges and blurred side-fill); a top/bottom split-screen with no blur and no vertical border is not detected.
- When more than one vehicle could be the other party, the user must tap it; it is auto-selected only when exactly
  one is plausibly approaching.
- The left-of-centre rule needs the user to say the lane's left line is the centre line; passing and obstructions
  can't be seen in a two-vehicle reconstruction and only lower its confidence.
- The line-scan speed cue ignores motion slower than ~7 mph (it can't tell it from image-fixed structure); slower
  speeds come from feature tracking.
- Burned-in speed / limit overlays are read with Apple Vision (macOS only); elsewhere they are ignored.
- The camera-height prior depends on the camera vehicle's type, which the user states at upload; a wrong type can
  reject the true camera height (the bridge clip uploaded as a car: 4.04 m rejected; as a semi: 3.55 m accepted).
- Vehicle sizes are typical values per type, not the actual vehicles'. A box's bottom edge is taken as the vehicle's
  nearest end at road level (contact-to-centre = half the length); the real contact is often a tyre, closer to the
  centre. On the synthetic clips, giving B its true (longer) size raised B's median position error by 0.15 m in
  every distance bin (1.13 -> 1.28 m at 0-10 m), so this offset is part of that error (docs/edge-cases.md V-02).
- B's suggested type comes from its detector class and a height measured from its boxes; the height can misread
  (on the bridge clip a car measured 2.9-3.3 m and was suggested as a van). It is a suggestion the user confirms.
- A semi with trailer is one rectangle; the trailer's swing in a turn isn't modelled (its facts lose confidence).
- Outside evidence is never interpreted automatically: photos are tagged by the user, and pre-fill only suggests.
  The pre-fill parser looks for CR-3 field labels and misses fields on layouts it doesn't recognise; scanned PDFs
  without a text layer aren't OCR'd (upload a photo of the page instead). HEIC and OCR need macOS.
- Police contributing-factor codes and cited statutes map to a rule only where the code names the same duty
  (`evidence/cr3.py`); other codes are shown but change nothing. Snow, slush and ice use the wet friction (an
  over-estimate): the stopping-distance model has only dry and wet.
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
| `backend/crashlens/fault/` | Deterministic fault engine + `rules.yaml`; statute texts in `fault/statutes/` |
| `backend/crashlens/vehicle_types.yaml` | Every vehicle type's dimensions, camera-height prior and braking (its 3D model: `frontend/src/config/vehicleModels.ts`) |
| `backend/crashlens/evidence/` | Outside evidence: storage and hashing, CR-3 codes, annotations, facts, pre-fill, export |
| `blender/` | Procedural vehicles/road/signals; dashcam renderer, replay renderer, glTF export |
| `samples/` | Rendered dashcam clips with exact ground truth and accuracy scores |
| `backend/fixtures/demo-left-turn/` | Cached demo case (shown with `make demo`) |
| `frontend/` | React + Vite + TS + Tailwind + react-three-fiber |

## Future work

**Second-video analysis.** A second video is stored, hashed and listed, but not analysed: reconstructing from two
unsynchronised cameras needs time alignment and a shared ground plane.

**AI photo interpretation.** Photos are tagged by the user; nothing reads damage, signs or road conditions from the
pixels.

**Articulated tractor-trailer.** A semi with trailer is one long rectangle; modelling the tractor and trailer as two
linked bodies would follow the trailer's swing in a turn instead of only lowering confidence.

**Rear-facing cameras and witness footage (refused today).** A rear camera reverses the geometry (the scene recedes
from the camera, the camera car is the one being approached); witness footage needs both drivers to be other
vehicles, with the camera car's own motion only as the viewpoint. Both are refused at upload until that is built.

**Multi-vehicle crashes (refused today).** Facts and rules are written for two drivers; a third vehicle in contact
needs per-pair facts and a split across three or more parties.

## Team and contributions

<!-- PLACEHOLDER: fill in names (and optional profile links); keep or edit the stage split. Remove this comment. -->

| Name | Built |
|---|---|
| [NAME] | [stages, e.g. ingest and frames (1-2)] |
| [NAME] | [stages, e.g. detection and reconstruction (3-4)] |
| [NAME] | [stages, e.g. facts, fault rules and disputes (5-6), frontend] |

Later solo work by [NAME]: validation and accuracy evaluation, performance work (`docs/perf-notes.md`), vehicle types,
external evidence.

## Disclaimer

An engineering project. The fault split is not legal advice, not a substitute for an attorney, and not an
official fault determination.

## Data and licenses

The rendered samples in `samples/{left-turn,red-light,rear-end}` are generated by this repo's Blender scripts.
YOLO11 weights are from Ultralytics (AGPL-3.0) and are downloaded, not redistributed.
3D vehicle models in `frontend/public/models/kenney/` are from Kenney's Car Kit 3.1 (CC0 1.0; licence file included,
sources in `frontend/public/models/LICENSES.md`). The CR-3 code lists in `backend/crashlens/evidence/cr3.py` are copied
from TxDOT's CR-3 code sheet (4/1/2023). Evidence test fixtures are generated in code and marked "SAMPLE: NOT A REAL
REPORT / NOT A REAL PHOTO"; no real document or photo is committed.
Every library, model, asset, font, dataset and legal source is credited, with its licence, on the app's
**Credits & licenses** page (footer of every screen, or `?page=credits`; regenerated from the manifests by
`make licenses`, checked in CI). The licence audit, including what Ultralytics' AGPL-3.0 means for this repo and the
options, is in [docs/licensing.md](docs/licensing.md).
Project license: see [LICENSE](LICENSE) (PLACEHOLDER until the team picks one).
<!-- TODO: source and license of samples/real clips. -->
