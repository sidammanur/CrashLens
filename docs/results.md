# Results

Moved here from the README on 2026-12-23 (redesign Phase 3); synthetic and real-world numbers updated the same day after the video decoder change. Every number matches `docs/resume-numbers.md` and the results file it names.

## Results

### Synthetic rendered clips (end to end)

**4 Blender-rendered clips** (left turn, red light, rear-end, lane change; `samples/`), each with 3 click-noise seeds
per noise level, so 12 runs per row. Clean renders with exact ground truth, **not real-world accuracy**.

Source: `results/eval_synthetic_noise1.5_seed1_9dd5d33.json` and `results/eval_synthetic_noise{1.5,3}_seed{1,2,3}_9dd5d33-dirty.json`
(`make eval-sweep` at `9dd5d33`, 2026-12-23, Apple M5, 24 GB, macOS 26.6.2; the "-dirty" runs had uncommitted
changes to samples, tests and docs only, the pipeline code is that of `9dd5d33`). These are the first runs after the
video decoder changed (`crashlens/pipeline/decode.py`). The fault rules need every numeric fact to hold by 2 sigma of
the *measured* error for the case's calibration source (see "Rule margins" below), so the clips abstain often: the
measured error of clicked calibration on real roads is far larger than on these renders.

| Simulated click noise | Correct | Abstained | Wrong driver | Own-speed median error per run | Own-speed MAE per run |
|---|---|---|---|---|---|
| ±1.5 px | 6/12 | 6/12 | **0** | 1.6–7.0 % (median 4.0 %) | 2.24–5.83 mph |
| ±3.0 px | 1/12 | 11/12 | **0** | 3.9–14.4 % (median 6.3 %) | 3.09–9.25 mph |

By clip: red light correct in 4/6 runs (2 abstained), left turn 3/6 (3 abstained, all at ±3 px), rear-end 0/6 and
lane change 0/6 (all abstained). **Red light at ±3 px, seed 2 now gives no verdict**: it was correct before the
decoder change (`1c85db0`); with the new decoder B's light reads green and B is never placed past its stop line, so
no rule applies. The other red-light abstention (±3 px, seed 3) is the physical-plausibility check (`b62844b`,
`1c85db0`), as before. The other car's position error at 20–40 m is 1.23, 2.90 and 1.04 m (median per seed at
±1.5 px). Against the published sweep at `1c85db0` (3 clips, no lane change: 5/9 and 3/9 correct, 0 wrong driver)
three runs changed: the left turn gains a verdict at ±1.5 px, seed 1 and loses one at ±3 px, seed 2, and the red
light loses its ±3 px, seed 2 verdict. `make eval`
(±1.5 px, seed 1): 2 correct, 2 abstained, 0 wrong driver.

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
| KITTI-TEST · oracle | 11 | 13.1 % (4,151) | 1.55 m (1,320) | 0.46 m | 0.82 | `real_kitti_test_9dd5d33` |
| KITTI-TEST · realistic | 10 | 29.2 % (4,083) | 4.10 m (1,297) | 0.91 m | 0.66 | same |
| AV2 · oracle | 25 | 12.8 % (3,768) | 0.78 m (2,042) | 0.30 m | 0.91 | `real_av2_9dd5d33` |
| AV2 · ideal clicks ±3 px, painted lines | 12 | 16.9 % (1,828) | 1.80 m (1,608) | 0.59 m | 0.75 | `real_av2_ideal_jitter3_9dd5d33` |
| AV2 · ideal clicks ±3 px, curb side | 10 | 30.7 % (1,492) | 2.96 m (420) | 0.66 m | 0.56 | same |
| AV2 · realistic, painted lines | 10 | 29.9 % (1,531) | 2.12 m (1,108) | 0.88 m | 0.59 | `real_av2_9dd5d33` |
| AV2 · realistic, low confidence | 12 | 43.7 % (1,789) | 5.67 m (886) | 1.70 m | 0.50 | same |

Self-calibration is the main error source: with the true calibration the own-speed error is ~13 % on both datasets;
with corners placed automatically it is **about 30 %** (29.2 % on KITTI-TEST, 29.9 % on Argoverse 2). Degraded copies
of KITTI-TEST (heavy H.264, down-scaling, barrel distortion, half frame rate, motion blur) are in the same results file.

**These numbers changed when the video decoder changed, in both directions.** The runs above (`9dd5d33`, 2026-12-23,
Apple M5) are the first with `crashlens/pipeline/decode.py` (PyAV and one fixed colour converter, so every machine
reads the same pixels); nothing else in the pipeline changed and nothing was tuned. With automatic corners KITTI-TEST
went from 20.4 % to 29.2 % own-speed error (9 sequences calibrated, now 10) and Argoverse 2 from 36.4 % to 29.9 %
(painted lines found in 11 logs, now 10); the low-confidence Argoverse 2 corners went from 33.1 % to 43.7 %. The
decoded colours differ from the old OpenCV conversion by a level or two, and automatic corner placement is sensitive
to that: it finds paint by colour and contrast, so a slightly different colour moves where the corners land. With
the true calibration (12.9 → 13.1 % KITTI, 13.0 → 12.8 % AV2) or simulated clicks (16.2 → 16.9 %), which don't
search for paint, the numbers moved by under 1 point. The earlier runs are `real_kitti_test_42ace88`,
`real_av2_42ace88` and `real_av2_ideal_jitter3_42ace88`.

Corner snapping finds paint by colour (yellow) and stripe shape against a noise-relative contrast bar (`c400a87`).
Before the decoder change, against the runs before that (`1229a02`, `fd5fb0e`, `fbe51b7`): KITTI-TEST realistic had
improved from 29.5 % to 20.4 % own speed and 3.82 to 2.91 m along the road (corners on paint 35/36, was 34/36); on AV2
the finder used paint in 11 of 25 logs (was 7) and failed to calibrate 1 (was 3), with own speed 36.4 % (was 38.9 %)
but 2.24 m along the road (was 1.66 m on the 7 logs then); ideal clicks were essentially unchanged (16.2 % vs 15.7 %,
1.75 m vs 1.81 m). The fault layer's error models still come from the earlier pairs files (`kitti_test_1229a02`,
`av2_ideal_jitter3_fbe51b7`) and were not regenerated, so the fault-layer table below is unchanged.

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
