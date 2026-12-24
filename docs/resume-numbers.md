# Resume numbers

Every number that could go on a resume, where it came from, and whether it's safe to quote. Rule: if the "Quote?"
column says no, don't use it yet. Rerun the command on the same machine before an interview if the code has changed.

Machine for all rows unless noted: **Apple M5 (4P+6E CPU, 10-core GPU, 24 GB), macOS 26.6.2, Python 3.11.18,
torch 2.15.0, OpenCV 4.11.0**. Date: **2026-11-23**. Power: noted where it matters (timings only).

## Accuracy

| Number | Value | File | Command | Quote? |
|---|---|---|---|---|
| Synthetic verdicts, normal clicking (±1.5 px) | 6/12 correct, 6 abstained, 0 wrong driver (4 clips: red light and left turn correct in all 3 runs, rear-end and lane change abstain; was 5/9 on 3 clips @ `1c85db0`) | `results/eval_synthetic_noise1.5_seed1_9dd5d33.json`, `..._seed{2,3}_9dd5d33-dirty.json` | `make eval-sweep` @ `9dd5d33` (seeds 2 and 3 with uncommitted non-pipeline changes; the pipeline code is the same as `9dd5d33`), 2026-12-23 | Yes, always say "on 4 synthetic rendered clips" |
| Synthetic verdicts, sloppy clicking (±3 px) | 1/12 correct, 11 abstained, 0 wrong driver (only red light at seed 1 is correct; red light at seed 2 was correct before the video decoder change and now gives no verdict; was 3/9 @ `1c85db0`) | `results/eval_synthetic_noise3_seed{1,2,3}_9dd5d33-dirty.json` | same | Yes, with "synthetic" |
| Synthetic own-speed median error (±1.5 px) | 4.0 % (median of 3 runs over 4 clips; range 1.6–7.0 %; was 3.6 % on 3 clips @ `1c85db0`) | same as row 1 | same | Yes, with "synthetic" |
| Synthetic own-speed MAE (±1.5 px) | 2.24–5.83 mph per run (was 0.80–3.33 on 3 clips @ `1c85db0`) | same as row 1 | same | Yes, with "synthetic" |
| Synthetic other-car position error at 20–40 m (±1.5 px) | 1.04–2.90 m (median per run; was 0.82–2.60 m on 3 clips @ `1c85db0`) | same as row 1 | same | Yes, with "synthetic" |
| Real-world own-speed error vs KITTI raw OXTS (10 drives, fixed rectangle from the true camera matrix) | MAE 1.71 mph, median 7.9 % | `results/eval_kitti_88ec2cc.md` | `make eval-kitti-raw` @ `88ec2cc`, 2026-12-11 | Only as "with the true camera geometry"; superseded by the table below |
| Real-world own-speed error vs OBD-II | [PENDING] | `results/eval_obd_<sha>.md` | `make eval-obd` (needs your drives) | No: not measured |
| Real-world crash-type / verdict accuracy | [PENDING] | n/a | needs footage you have rights to, with known outcomes | No: not measured |

## Real-world measurement accuracy (2026-12-23, Apple M5)

Only KITTI-TEST and Argoverse 2 rows may be quoted (owner's rule: never TUNE). ORACLE = the dataset's true camera
intrinsics and height (an upper bound); REALISTIC = what a user gets (automatic lane corners, app lane width, camera-type
lens prior); LOW CONFIDENCE = the corners rest on a curb or road edge. "Before" = the calibration before the
2026-12-11 changes (`c40ec01`..`44a897e`); "after" = with them. Counts: own speed in analysis frames (10/s), position in
matched vehicle-frames in the 10–20 m band. Across-road: the new corner finder is kept (a hybrid with the old one
helped KITTI but was worse on AV2: `results/real_av2_hybridfinder_91a7461-dirty.md`).

The rows at `9dd5d33` are the first runs after the video decoder changed (`crashlens/pipeline/decode.py`, PyAV with a
fixed colour conversion, so a Mac and Linux read the same pixels). The pipeline code is otherwise unchanged and nothing
was tuned: automatic corners moved from 20.4 % to 29.2 % on KITTI-TEST and from 36.4 % to 29.9 % on Argoverse 2. Quote
them together as "about 30 % median error with automatic corners". Automatic corner placement is sensitive to small
colour changes in the decoded frames; the true-calibration and clicked rows moved by under 1 point.

| Dataset · split · mode | Seqs | Own-speed median error (n) | Position along the road, 10–20 m: median (n) | File | Command | Quote? |
|---|---|---|---|---|---|---|
| KITTI tracking · TEST · oracle | 11 | 13.1 % (4,151) | 1.55 m, 10.6 % of range (1,320) (was 12.9 % @ `42ace88`, before the decoder change) | `results/real_kitti_test_9dd5d33.md` | `make eval-kitti ARGS="--split test"` @ `9dd5d33`, 2026-12-23 | Yes, as "with the true camera calibration" |
| KITTI tracking · TEST · realistic, before | 6 | 45.4 % (2,501) | 6.46 m, 42.6 % (794) | `results/real_kitti_test_from_0d32a01_dd4c89b.md` | `eval_real.py --split test --resummarize` of the `0d32a01` run | As the "before" only |
| KITTI tracking · TEST · realistic, after | 10 | 29.2 % (4,083) | 4.10 m, 26.4 % (1,297) (was 9 seqs, 20.4 %, 2.91 m @ `42ace88`, before the video decoder change; 29.5 %, 3.82 m @ `1229a02`, before colour snapping) | `results/real_kitti_test_9dd5d33.md` | as above | Yes, with "KITTI-TEST, automatic calibration" |
| Argoverse 2 · val, 25 logs · oracle | 25 | 12.8 % (3,768) | 0.78 m (2,042) (was 13.0 % @ `42ace88`, before the decoder change) | `results/real_av2_9dd5d33.md` | `make eval-av2` @ `9dd5d33`, 2026-12-23 | Yes, as "with the true camera calibration" |
| Argoverse 2 · realistic, before | 3 | 61.5 % (447) | 7.87 m, 55.3 % (763) | `results/real_av2_dd4c89b.md` | `make eval-av2` @ `dd4c89b` | As the "before" only |
| Argoverse 2 · realistic, after (painted lines) | 10 | 29.9 % (1,531) | 2.12 m (1,108) (was 11 logs, 36.4 %, 2.24 m @ `42ace88`, before the video decoder change; 7 logs, 38.9 %, 1.66 m @ `fd5fb0e`) | `results/real_av2_9dd5d33.md` | as above | Yes, with "10 of 25 logs had paint the finder used" |
| Argoverse 2 · realistic, after (low confidence) | 12 | 43.7 % (1,789) | 5.67 m (886) (was 13 logs, 33.1 %, 3.12 m @ `42ace88`; 15 logs, 25.0 %, 2.33 m before that) | same | same | Yes, labelled low confidence |
| Argoverse 2 · ideal clicks (HD map) ±3 px, painted lines | 12 | 16.9 % (1,828) | 1.80 m (1,608) (was 16.2 %, 1.75 m @ `42ace88`, before the decoder change; 15.7 %, 1.81 m @ `fbe51b7`) | `results/real_av2_ideal_jitter3_9dd5d33.md` | `cd backend && .venv/bin/python scripts/eval_real.py --dataset av2 --calibration ideal --variants clean --click-jitter 3` @ `9dd5d33` | Yes, as "a user's clicks on painted lines, simulated from the HD map" |
| Argoverse 2 · ideal clicks ±1.5 px, painted lines | 12 | 15.4 % (1,828) | 1.69 m (1,669) (not rerun after the decoder change) | `results/real_av2_ideal_jitter1.5_e710816-dirty.md` | same with `--click-jitter 1.5` | Only with "before the decoder change" |
| KITTI tracking · TUNE · realistic, after | 9 | 23.7 % | 3.81 m, 24.6 % | `results/real_kitti_tune_6a33b5e.md` | `make eval-kitti ARGS="--split tune --variants clean"` | **No: tuned on it** |

## Fault layer under real measured error (2026-12-17, Apple M5)

No public dataset pairs crash video with fault outcomes: the fault layer is validated on 17 rendered crash scenarios
(16 ran; the stop-sign scenario has no frame where the other car is in view) with each calibration source's measured
error injected, 200 trials per scenario and level. File: `results/fault_noise_45e2753.md`, pinned row for row by
`backend/tests/snapshots/fault_noise_rows.json`; command `make check-harness` (or `make eval-fault-noise
PAIRS=backend/data/eval_real/kitti_test_1229a02/pairs.json ARGS="--trials 200 --clicked-pairs
$PWD/backend/data/eval_real/av2_ideal_jitter3_fbe51b7/pairs.json"`) @ `45e2753`, 2026-12-17. Identical on all 153 rows
to `23d4ab2`; the change from the earlier `fb8a29b` figures came with `c400a87` (corner snapping by colour and shape),
see `docs/harness-drift-20261217.md`.

| Calibration source · noise | Correct | Abstained | Wrong driver | Quote? |
|---|---|---|---|---|
| User's clicks on paint · smooth 1× | 733 / 3,200 | 2,461 | 6 (0.19 %) | Yes, with "synthetic crashes, real measured error" |
| User's clicks · harsh 1× | 711 | 2,479 | 10 (0.31 %) | Yes, as the stress test |
| Automatic corners · smooth 1× | 581 | 2,589 | 30 (0.94 %) | Yes, with the same wording |
| Automatic corners · harsh 1× | 559 | 2,594 | 47 (1.47 %) | Yes, as the stress test |
| True calibration · 1× | 604 | 2,595 | 1 | Yes |

Known limitation (not fixed, documented in the README): the remaining wrong-driver trials are rear-ends where noise
makes the car ahead look like it cut in (unsafe lane change charged to it) and, with automatic corners only, the
camera-car left turn whose own turn isn't recovered (a red seen after the turn credited to the oncoming car).
Labelled low confidence in the UI: all left-turn ones (27/27 auto smooth 1×; the inferred light is never firm on its
own), none of the rear-end ones (0/6 clicked, 0/3 auto). Unlabelled wrong driver: 0.19 % clicked, 0.09 % auto.
Known limitation, quote it beside the rate: in rear-end scenarios the car ahead is sometimes wrongly charged with an
unsafe lane change, up to 10 of 200 trials at 1× noise and up to 16 of 200 at 2× (P0 in `docs/tracking-after-main.md`).
Previously published: `results/fault_noise_fb8a29b.md` (9 clicked wrong driver, 0.28 %), before `c400a87`.
Superseded: `results/fault_noise_b4c0ee2.md` (3 samples, before the rule audit; 1.5 % wrong driver).

## Performance (Apple M5)

| Number | Value | File | Command | Power | Quote? |
|---|---|---|---|---|---|
| Baseline pipeline time per clip | ≈ 7.2 s (21.55 s for 3 clips × 70 frames) | `results/bench_baseline_a41d100.md` | `make bench LABEL=baseline` @ `a41d100` | Battery | Yes as "≈ 7 s per clip"; rerun on AC to firm up |
| GPU (MPS) vs CPU, end to end | 2.71× | `results/bench_b-{mps,cpu}_589ec4a.md` | `make bench` with `CRASHLENS_DEVICE=mps/cpu` @ `589ec4a` | Battery (both) | Yes |
| GPU (MPS) vs CPU, detection stage | 3.89× | same | same | Battery (both) | Yes |
| YOLO11s per frame, MPS vs CPU (isolated) | 25.7 ms vs 103.5 ms | n/a (printed) | `backend/scripts/microbench/yolo_device.py` | n/a | Yes, as a microbenchmark |
| Single YOLO pass instead of two, detection stage | 1.6–1.9× (three run sets: 1.84×, 1.57×, 1.87×) | `results/bench_c-batch1_acc92f7.md`, `results/bench_L*_fb9e31a.md`, `results/bench_rr_2bd567b.md` | `make bench`, `make bench-ladder`, `make bench-rr` | mixed; see perf-notes | Yes as "≈ 1.6–1.9×"; never a single figure |
| Batch size curve | batching 4–16 slower than batch 1 | `results/bench_c-batch{1,4,8,16}_acc92f7.md` | `make bench` with `CRASHLENS_YOLO_BATCH` | AC | Yes (as a finding) |
| Core ML Neural Engine per frame (isolated) | 12.3 ms vs 25.7 ms PyTorch-MPS, 19/19 boxes agree | n/a (printed) | `backend/scripts/microbench/coreml_units.py` | n/a | Yes, as a microbenchmark |
| Core ML Neural Engine, detection stage | 1.15–1.46× over single-pass MPS | `results/bench_d-coreml-ane_926d778.md`, ladder, interleaved | as above | AC | Only with its accuracy cost (one extra abstention) |
| Own-motion at half resolution, reconstruction stage | 1.5–1.6× (1.60×, 1.59×, 1.54×) | `results/bench_f-ego0.5_e595eff.md`, ladder, interleaved | as above | AC | Yes, with the ±3 px accuracy note |
| Vectorised projection (isolated) | 60× (677 µs → 11 µs per 70 boxes); no end-to-end effect | n/a (printed) | `backend/scripts/microbench/projection_and_ego_scale.py` | n/a | Only as "and why it didn't matter" |
| End-to-end speedup, baseline → all optimisations | ≈ 1.5–1.8× (interleaved median 1.82×, range 0.90–2.69; ladder lower bound 1.50×) | `results/bench_rr_2bd567b.md`, `results/bench_L*_fb9e31a.md` | `make bench-rr` | AC | **No: [PENDING clean `make bench-rr` on AC, nothing else running]** |
| Per-clip time after optimisation | [PENDING, same run] | `results/bench_rr_<sha>.md` | `make bench-rr` | AC | No |
| Own-speed integrator cost after the robust fit | 8.48 -> 22.60 ms per reconstruction (median of 30) | `backend/scripts/microbench/integrator.py` | `PYTHONPATH=. .venv/bin/python scripts/microbench/integrator.py` | battery | Only as a component cost; the end-to-end timings above predate the Section 2 accuracy commits (`3821c52`..) and need a plugged-in `make bench` |
| Peak memory, baseline | 1.58 GB | `results/bench_baseline_a41d100.md` | `make bench` | Battery | Yes |
| Flame graph before/after | [PENDING] | `results/profile_<sha>.svg` | `make profile` (needs sudo) | AC | No: not generated |

## Engineering

| Number | Value | File | Command | Quote? |
|---|---|---|---|---|
| Automated tests | 280 backend (4 skipped) + 94 frontend, passing | n/a | `make test` @ `d0f7b0b`, 2026-12-10 | Yes (recount before quoting) |
| Optimisations measured with predicted vs measured speedup | 7 (a–g) | `docs/perf-notes.md` | n/a | Yes |
| Correctness bug found by an optimisation | the original detector updated ByteTrack twice per frame | `docs/perf-notes.md`, entry (c) | n/a | Yes (a good interview story) |

## Resume bullet status

- **General SWE / ML bullet** ("validated speed estimates within __ % of OBD-II ground truth across __ drives"):
  **blocked** on OBD-II drives. A synthetic-only version is possible but must say "on synthetic rendered clips".
- **Systems / performance bullet** ("cutting per-clip processing from __ s to __ s"): **blocked** on the clean
  interleaved run. Usable now: "3.9× detection speedup on the Apple GPU vs CPU", "1.6–1.9× by removing a duplicate
  network pass (and fixing a tracker bug it hid)", "Amdahl's-law predictions checked against measurements for 7
  optimisations, including 3 that didn't pay off and why".

Practice questions on these numbers, with answers and sources: [interview-qa.md](interview-qa.md).
