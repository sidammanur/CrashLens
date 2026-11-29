# Performance notes

Every entry: a hardware hypothesis, an Amdahl's-law prediction computed from the baseline **before** the change
is measured, the measured result (only from a recorded run), and a plain-English explanation.

## Method

- **Workload:** the full pipeline (upload → ingest → frames → detection → calibration → reconstruction → facts →
  verdict) on the 3 rendered sample clips, fixed calibration clicks (±1.5 px, seed 1). `make bench`.
- **Discipline:** each clip in its own process; 1 warm-up run discarded (model load, caches); median of 5 runs.
  Per-stage times come from each case's `timings.json`. Accuracy (own-speed error, verdict) is recorded for every
  run, so speed and accuracy are always reported together.
- **Comparisons:** only between runs with the same machine fingerprint (`bench.py --compare` refuses otherwise).
- **Amdahl's law:** if a fraction *p* of the time is sped up by *s*, the total speedup is 1 / ((1 − p) + p/s).
  Removing work entirely is *s* → ∞, so the ceiling is 1 / (1 − p).

## Baseline

`results/bench_baseline_a41d100.{json,md}`: Apple M5 (4P+6E CPU, 10-core GPU, 24 GB), macOS 26.6.2, Python 3.11.18,
torch 2.15.0, OpenCV 4.11.0. **Recorded on battery power**; the plan asks for AC. All comparisons below were made
on the same power state in the same session, but rerun on AC before quoting absolute numbers.

| Stage (3 clips, sum of per-clip medians) | Seconds | Share |
|---|---|---|
| ingest (probe, hash, jolt scan) | 0.498 | 2.3 % |
| extract_frames (decode + JPEG write) | 0.749 | 3.5 % |
| detect_track (YOLO11s ×2 passes, ByteTrack, light colour) | 12.726 | 59.1 % |
| reconstruct (own-motion, projection, smoothing) | 7.415 | 34.4 % |
| facts + rules | 0.003 | 0.0 % |
| **total** | **21.552** | |

Peak RSS 1583 MB. Own-speed median error 1.2–3.2 %; 3/3 verdicts correct.

**Profile of one clip** (cProfile inside the worker thread; profiler overhead inflates Python-heavy code):

- Detection, 4.4 s: 2.75 s sits in a `torch.tensor` call inside NMS. On Apple's MPS backend, kernels are queued
  asynchronously; the first operation that needs a result on the CPU waits for the queue to drain. So that 2.75 s
  is GPU inference time (~20 ms per pass × 140 passes), not tensor creation. JPEG decoding: 0.25 s.
- Reconstruction, 2.6 s: Lucas-Kanade optical flow 0.78 s, CLAHE contrast equalisation 0.56 s, ECC image alignment
  0.35 s, line-scan speedometer 0.45 s, video decode 0.13 s.

---

## (a) Keep frames in memory (`CRASHLENS_FRAMES=memory`)

**Change.** Frame extraction keeps the decoded frames; detection, the hood mask and the traffic-light colour read
them from memory instead of decoding the JPEGs again. JPEGs are still written, because the calibration screen
shows them.

**Hypothesis.** Each JPEG decode moves ~2.7 MB of pixels through the CPU and spends cycles on entropy decoding
and the inverse DCT, work that produces bytes we already had. Detection decodes every frame twice (track pass and
predict pass) and the mask and light code decode some again.

**Prediction.** Profile: 140 `imdecode` + 71 `imread` = 0.25 s per clip, ~0.75 s over 3 clips → p = 0.75 / 21.55
= 3.5 %, removed entirely: **1 / (1 − 0.035) = 1.036×** (≈ 21.55 → 20.8 s). Accuracy may move slightly: the
detector now sees the original frame instead of a JPEG-compressed copy.

**Measured.** `results/bench_a-memframes_a8c7ab3.md` vs baseline, same machine and power state:
total **21.55 → 21.11 s = 1.021×** (predicted 1.036×). Detection 12.73 → 12.14 s (−0.59 s; predicted −0.75 s);
the per-run detection ranges no longer overlap on two of three clips, so that part is real. The total gain is the
same size as the run-to-run jitter in reconstruction (±0.1–0.3 s per clip), so treat 1.02× as "small but real in
detection", not as a precise number. Cost: peak RSS **1583 → 1866 MB** (+283 MB: 70 frames × 2.7 MB stay resident,
plus allocator slack). Accuracy (`results/eval_synthetic_noise1.5_seed1_frames-memory_a8c7ab3.md`): 3/3 verdicts
correct; own-speed median error 2.5 / 1.2 / 3.3 % vs 2.5 / 1.2 / 3.2 % (left turn / red light / rear-end).

**Why less than predicted.** cProfile attributes C-call time well, but some of the decode overlapped with GPU work
already in flight (the CPU decodes the next frame while the GPU is still busy), so removing it saves less wall time
than its CPU time.

**In plain English.** We were saving each photo to disk as a JPEG and then opening it again for the detector, twice.
Handing the detector the picture we already had in memory skips that. It's a small win because decoding a JPEG
takes about a millisecond and the neural network takes about twenty.

---

## (b) YOLO on the Apple GPU (`CRASHLENS_DEVICE=auto|cpu|mps`)

**Change.** The device is now an explicit switch. The original code already picked MPS whenever it existed, so the
baseline was already on the GPU; this entry measures what the GPU buys by benchmarking the CPU counterfactual
(`CRASHLENS_DEVICE=cpu`, with (a) on in both runs).

**Hypothesis.** YOLO11s at 1280 px is ~29 GFLOPs of convolutions per frame: thousands of independent
multiply-adds per output pixel, which a GPU's many ALUs run in parallel while the CPU's 10 cores (and their SIMD
units) can't keep up. The model's weights (~19 MB) fit in cache-friendly chunks, so this is compute-bound, the case
where a GPU helps most.

**Prediction.** Microbenchmark (`model.predict` on one 1280×720 frame, median of 15 after 3 warm-ups,
same machine): **MPS 25.7 ms, CPU 103.5 ms, s = 4.03**. With (a) on, the 420 YOLO passes (3 clips × 70 frames
× 2 passes) take ≈ 420 × 25.7 ms = 10.8 s of the 21.11 s total. On the CPU they'd take ≈ 43.5 s, giving a total of
≈ 53.8 s. Seen from the CPU run: p = 43.5 / 53.8 = 0.81 sped up by 4.03, so
**1 / (0.19 + 0.81 / 4.03) = 2.55×** in favour of MPS. Accuracy should be unaffected apart from floating-point
differences between the two backends.

**Measured.** Same commit `589ec4a`, same machine and power state, (a) on in both:
`results/bench_b-mps_589ec4a.md` **20.79 s** vs `results/bench_b-cpu_589ec4a.md` **56.28 s**:
MPS is **2.71× faster end to end** (predicted 2.55×). Detection alone: 46.68 → 12.01 s = 3.89× (microbenchmark
predicted 4.03×). Accuracy identical on both devices (`results/eval_synthetic_noise1.5_seed1_device-{mps,cpu}_frames-memory_589ec4a.md`):
3/3 verdicts, own-speed median error 2.5 / 1.2 / 3.3 %.

**Why the end-to-end prediction was low.** The prediction assumed the non-YOLO part of detection (ByteTrack,
NMS, light colour, hood mask) costs the same on both devices. It doesn't quite: on the CPU run those steps compete
for the same cores as inference, and reconstruction also got slower (7.36 → 7.95 s) because the machine ran hotter
for longer. Per-pass the microbenchmark was close (4.03× vs 3.89×), so the model of the GPU itself held.

**In plain English.** The detector is a big stack of multiplications that can all happen at once. The GPU has
hundreds of small calculators built for exactly that; the CPU has ten big ones built for doing different things in
sequence. Running the detector on the GPU is the single largest speed factor in the pipeline.

---

## (c) One batched YOLO pass feeding ByteTrack (`CRASHLENS_YOLO_BATCH=N`)

**Change.** The original loop called `model.track()` and then `model.predict()` on every frame with identical
arguments: two full network passes. Now one `model.predict()` call takes N frames at a time, and the same boxes
are fed to a ByteTrack instance configured exactly like Ultralytics' own (`bytetrack.yaml`, frame_rate 30, no
update on empty frames). `0` keeps the original code.

**Bug found while doing this.** Checking that both paths give the same detections showed they don't, because the
original was wrong: after the first `track()` call, Ultralytics leaves its tracking callbacks attached to the
model's shared predictor (registered twice), so the "plain" `predict()` pass also ran the tracker. In a 40-frame
test the tracker's frame counter reached 50, and 25 of the 40 "untracked" results carried track ids, i.e. they
were tracker-filtered boxes, not the raw detections the code meant to keep. The single-pass version does what the
original comment intended: raw detections, with an id from one tracker update per frame. So outputs are not
bit-identical to the baseline, and accuracy is re-checked with the full click-noise sweep, not just `make eval`.

**Hypothesis.** (1) Removing the duplicate pass halves GPU work in detection. (2) Batching should amortise
per-call overhead (Python pre/post-processing, kernel launches, CPU-GPU synchronisation) over N frames and keep
the GPU busier.

**Prediction.** From (b) on `589ec4a`: 420 passes × 25.7 ms ≈ 10.8 s of the 20.79 s total is YOLO; one pass removes
half, p = 5.4 / 20.79 = 0.26 removed entirely: **1 / (1 − 0.26) = 1.35×** (≈ 15.4 s). Batching: a
microbenchmark (64 frames, median of 5, same machine) measured **24.4 / 25.2 / 26.1 / 26.5 / 27.2 ms per frame at
batch 1 / 2 / 4 / 8 / 16**, so batching is predicted to *cost* time here: about +2 ms × 210 frames ≈ +0.4 s at
batch 8 relative to batch 1. The launch-overhead hypothesis is rejected before the full run: at 1280 px one
frame already fills the GPU, so there is little idle time for batching to recover, and larger batches add memory
traffic (letterboxing and stacking N 1280-px tensors) without adding parallelism the GPU can use.

**Correction (found later).** The machine was plugged in between (b)'s runs (battery) and these (AC), so the
1.32× below compares different power states; `bench.py --compare` now refuses that. The batch-size curve itself is
all on AC and stands. The single-pass effect is re-measured on one power state in the ladder and interleaved runs
at the end: detection 1.6–1.9× faster, consistently.

**Measured.** Commit `acc92f7`, (a) on, compared with (b)'s MPS run on `589ec4a` (battery, see correction):

| Config | Total (s) | Detection (s) | Peak RSS (MB) | Speedup vs (b) |
|---|---|---|---|---|
| (b) two passes, MPS | 20.79 | 12.01 | 1867 | 1.00× |
| (c) one pass, batch 1 | **15.73** | **6.53** | 1863 | **1.32×** (predicted 1.35×) |
| (c) batch 4 | 16.15 | 7.10 | 1928 | 1.29× |
| (c) batch 8 | 17.72 | 7.48 | 1948 | 1.17× |
| (c) batch 16 | 16.08 | 7.22 | 1994 | 1.29× |

Files: `results/bench_c-batch{1,4,8,16}_acc92f7.md`. Batching is slower than batch 1 at every size, as the
microbenchmark predicted, and costs memory. **Batch 1 is the setting to use**; the switch stays for other hardware.

Accuracy, full click-noise sweep with (a)+(c) on (`results/eval_synthetic_noise{1.5,3}_seed{1,2,3}_frames-memory_yolo_batch-1_acc92f7.md`):
±1.5 px: 9/9 verdicts (baseline 9/9), own-speed median error 0.5–7.0 % (baseline 0.5–6.8 %); ±3 px: **8/9**
(baseline 7/9; the one miss is "insufficient evidence", not a wrong charge), 0.5–14.7 % (baseline 0.5–14.4 %).
Fixing the double tracker update didn't cost accuracy and recovered one abstention.

**Why slightly under the prediction.** The prediction counted only network time. ByteTrack now runs in our Python
loop rather than inside Ultralytics' callback, and NMS still runs once per frame on the CPU; both stay.

**In plain English.** We were running the neural network twice on every frame and throwing one answer away (and
the second run was secretly messing with the tracker). Running it once and handing those same boxes to the
tracker should cut detection time roughly in half. Feeding the GPU several frames at once usually helps, but here
one big frame already keeps it fully busy, so it doesn't.

---

## (d) Core ML on CPU / GPU / Neural Engine, FP16 (`CRASHLENS_COREML=cpu|gpu|ane`)

**Change.** YOLO11s exported to Core ML with FP16 weights at the pipeline's real input size (736×1280), run
through Ultralytics with the compute unit chosen by the switch. The exported model takes one image at a time, so
this uses (c)'s single pass at batch 1. Export (`make coreml-export`) runs in a separate venv with torch 2.7:
coremltools 9.0 fails to convert YOLO11's attention block under the project's pinned torch 2.15
(`TypeError: only 0-dimensional arrays can be converted to Python scalars`); running the exported model doesn't
need torch, so the project's stack is unchanged.

**Hypothesis.** The Neural Engine is a fixed-function matrix-multiply array built for exactly this kind of FP16
convolution network: more operations per watt and per cycle than the GPU's general-purpose shaders, and FP16 halves
the bytes moved per weight and activation compared with FP32. The CPU unit should be slower than the GPU (10 cores
vs a parallel array).

**Prediction.** Microbenchmark (30 frames of the left-turn clip, median, same machine; agreement = share of
PyTorch-MPS boxes matched by the Core ML model at IoU ≥ 0.7 with the same class):

| Backend | ms / frame | Agreement |
|---|---|---|
| PyTorch MPS (FP32), from (b) | 25.7 | reference |
| Core ML CPU only | 41.4 | 19/19 |
| Core ML CPU + GPU | **crashes**: `MPSGraphExecutable.mm: failed assertion 'Error: MLIR pass manager failed'` (reproducible; macOS 26.6.2, coremltools 9.0) | n/a |
| Core ML CPU + Neural Engine | **12.3** | 19/19 |

From (c) batch 1 (15.73 s): YOLO is 210 passes × 25.7 ms ≈ 5.4 s, p = 0.343. Neural Engine, s = 25.7 / 12.3 = 2.09:
**1 / (0.657 + 0.343 / 2.09) = 1.22×** (≈ 12.9 s). CPU only, s = 25.7 / 41.4 = 0.62: **0.83×** (slower).
GPU: not measurable on this machine.

**Measured.** Commit `926d778`, same machine and power state, (a) on, vs (c) batch 1 (15.73 s):

| Config | Total (s) | Detection (s) | Peak RSS (MB) | vs (c) | Predicted |
|---|---|---|---|---|---|
| (c) PyTorch MPS, one pass | 15.73 | 6.53 | 1863 | 1.00× | |
| (d) Core ML Neural Engine | **14.42** | **5.69** | 1765 | **1.09×** | 1.22× |
| (d) Core ML CPU only | 18.28 | 9.50 | 1778 | 0.86× | 0.83× |
| (d) Core ML GPU | crashes (see above) | | | | |

Files: `results/bench_d-coreml-{ane,cpu}_926d778.md`.

**Accuracy cost.** Full click-noise sweep on the Neural Engine
(`results/eval_synthetic_noise{1.5,3}_seed{1,2,3}_coreml-ane_frames-memory_926d778.md`): ±1.5 px **8/9** (PyTorch
9/9), ±3 px 8/9 (PyTorch with (c) 8/9); own-speed median error 0.4–7.0 % and 0.5–14.5 %. The new miss
(left turn, seed 3) is an abstention, not a wrong charge: with the FP16 model's slightly different boxes, B's
track no longer showed enough heading change to produce the `turning_left` fact, so no primary rule fired.
Rerunning that exact case with PyTorch (`CRASHLENS_YOLO_BATCH=1`) gives B 100 % with `turning_left` present.

**Why far below the prediction.** The microbenchmark timed `predict()` calls back to back, where every MPS call
pays the full wait for the GPU queue. Inside the pipeline, the GPU's asynchronous queue overlaps with CPU work
(letterboxing the next frame, NMS, ByteTrack), so PyTorch-MPS's effective cost per frame was lower than 25.7 ms
and there was less to win. Per frame, the whole detection stage went 31 → 27 ms, not 31 → 18 ms. Isolated
microbenchmarks overstate the share of a stage that overlaps with other work: Amdahl's p has to be the time on the
critical path, not the time the operation takes alone.

**Decision.** Not the default. 1.09× faster with one extra abstention in nine runs at normal clicking accuracy is
a worse trade than (c) alone for a tool whose output is a fault decision. Kept as a switch for batch processing,
where throughput matters more.

**In plain English.** Apple chips have a third processor, the Neural Engine, built only for running neural
networks with half-precision numbers. Converting the detector to Apple's format lets it run there, about twice as
fast per frame as on the GPU, with the same detections. The GPU option in Core ML crashed inside Apple's framework
on this macOS version, which is itself a finding: the export path is less mature than PyTorch's.

---

## (e) Vectorised homography projection (`CRASHLENS_VEC_PROJ=1`)

**Change.** `measure_other` projected each frame's box (its bottom-centre, where the tyres meet the road) through
the homography with its own NumPy call. Now all boxes go through one call. The own-motion code already projected
whole point arrays at once, so this was the only per-point loop left. Output is identical (test: same
measurements to 1e-9 m).

**Hypothesis.** A 3×3 homography applied to one point is a few dozen flops wrapped in microseconds of Python and
NumPy call overhead (argument parsing, array allocation, dispatch). Batching 70 points into one call amortises that
overhead and lets NumPy run the arithmetic as a tight SIMD loop.

**Prediction.** Microbenchmark (70 points, median of 200, same machine): **677 µs looped vs 11 µs vectorised
(60×)**. But `measure_other` runs twice per clip, so it saves ≈ 6 × 0.67 ms = 4 ms out of 15.73 s: p = 0.00025,
**predicted total speedup 1.0003×, below what the benchmark can resolve** (run-to-run jitter is ±0.1–0.3 s per
clip). The profile never showed projection as a hotspot; this entry exists because it's on the plan's ladder, and
the honest prediction is "no measurable change".

**Measured.** Commit `25a3845`, (a)+(c) on in both: with the switch **15.29 s**
(`results/bench_e-vecproj_25a3845.md`), without it on the same commit **15.81 s**
(`results/bench_c-batch1-ref_25a3845.md`). The 0.52 s gap is **noise, not this change**: detection, which (e)
doesn't touch, also differs by 0.18 s, and reconstruction by 0.28 s, while the change can account for 4 ms.
The same configuration measured 15.73 s and 15.81 s on two commits. So this run doubles as a measurement of the
benchmark's noise floor: **about ±3 % on the total**, which is why changes predicted below that (like this one) are
reported as "no measurable change". Accuracy identical (`results/eval_synthetic_noise1.5_seed1_frames-memory_vec_proj-1_yolo_batch-1_25a3845.md`):
3/3 verdicts, 2.5 / 1.2 / 3.3 %.

**In plain English.** We turned seventy small calculations into one big one, which is 60 times faster for that
step. But that step only ever took about a millisecond of a fifteen-second run, so the whole pipeline doesn't get
noticeably faster. Making a fast thing faster doesn't help; you have to find where the time actually goes.

---

## (f) Own-motion feature tracking on downscaled frames (`CRASHLENS_EGO_SCALE=0.5`)

**Change.** The windowed feature tracker (CLAHE contrast equalisation → corner detection → chained Lucas-Kanade
optical flow, ~1.5 s of the ~2.5 s own-motion time per clip) runs on frames resized by the scale factor, with a
camera whose homography is rescaled exactly (`H_s = H · diag(1/s, 1/s, 1)`, tested to map the same road point).
The line-scan speedometer and the bird's-eye ECC fallback stay at full resolution. (The tracker works on the
perspective image restricted to a road band, not on the bird's-eye view; the bird's-eye path is only the fallback.)

**Hypothesis.** CLAHE, corner detection and the image pyramids behind Lucas-Kanade are memory-bound: a few
operations per pixel, streamed through the caches once per frame. Half the width and height is a quarter of the
pixels, so those parts should cost about a quarter. The per-corner tracking cost doesn't shrink.

**Prediction.** Microbenchmark (9 windows of 0.2 s, left-turn clip, best of 3): **21.9 → 10.1 ms per window at
scale 0.5** (2.2×). At ~35 windows per clip that is ≈ 0.41 s per clip, ≈ 1.2 s over the benchmark:
p = 1.2 / 15.8 = 0.078 removed, **1.08× if nothing else changes**. But the same microbenchmark found the
half-resolution tracker accepted **0 of 9 windows vs 2 of 9 at full resolution**: pixel quantisation doubles the
metric error of each corner, and fewer survive the 0.12 m RANSAC threshold. Every rejected window falls back to
ECC alignment on the full-resolution bird's-eye view (~17 ms per call in the profile), which would eat the saving.
Net prediction: **≈ 1.0×, with a real risk to own-speed accuracy**; scale 0.75 is measured as a middle point.

**Measured.** Commit `e595eff`, AC power, (a)+(c) on, vs the same configuration at scale 1.0 on `25a3845` (AC):
reconstruction **7.36 → 4.59 s (1.60×)**, total **15.81 → 12.66 s (1.25×)** (`results/bench_f-ego0.5_e595eff.md`).
Scale 0.75: no gain (reconstruction 7.65 s; `results/bench_f-ego0.75_e595eff.md`, the rerun; the first run had 17–27 s
outlier runs and is kept as `…-run1-outliers…`). The ladder (1.59×) and interleaved run (1.54×) agree on the
reconstruction speedup at 0.5.

**The prediction was wrong, and why.** Predicted ≈ 1.0×; measured 1.25× total. Profile at scale 1.0 vs 0.5 (one
clip): Lucas-Kanade 0.80 → 0.22 s (3.6×), CLAHE 0.56 → 0.13 s (4.3×), corner detection 0.14 → 0.035 s (4×), ECC
fallback calls only 16 → 21. Two assumptions failed: (1) Lucas-Kanade's cost is dominated by building image pyramids
and gradients (per pixel), not by per-corner iterations, so it scales with area too; (2) the microbenchmark's 0/9
window acceptance was unrepresentative (no hood mask, different clicks); in the pipeline almost all windows still
pass. Lesson: measure the hotspot inside the real pipeline before trusting a microbenchmark of it in isolation.

**Accuracy.** Full sweep (`results/eval_synthetic_noise{1.5,3}_seed{1,2,3}_ego_scale-0.5_frames-memory_yolo_batch-1_e595eff.md`):
own-speed error **identical** to scale 1.0 at both noise levels (the line-scan sets forward speed where confident);
±1.5 px 9/9 verdicts; ±3 px **7/9 vs 8/9** (one more left-turn abstention, not a wrong charge). The tracker's
lateral and yaw motion feed the left-turn and time-to-collision facts, and those get noisier at half resolution.

**Decision.** Worth it for batch throughput; for single-case use, the extra abstention under sloppy clicking is a
judgement call. Off by default.

**In plain English.** Measuring the car's own motion means following little cracks and marks on the road from
frame to frame. Doing it on half-size pictures should be about twice as fast, but small pictures blur those
marks, so the tracker gives up more often and the slower backup method takes over.

---

## (g) Pipelined extraction and detection (`CRASHLENS_PIPELINE=1`)

**Change.** Frame extraction runs in a producer thread and hands each decoded frame to a bounded queue (8
frames); detection consumes frames as they arrive instead of waiting for all 70. A full queue blocks the producer
(back-pressure), so memory stays bounded. Implies in-memory frames. Detection's status owns the progress display,
so the UI never sees "frames ready" before detections exist. In this mode `detect_track` includes the overlapped
extraction, so per-stage times overlap and don't sum to the total.

**Hypothesis.** Decoding (CPU, video decoder) and inference (GPU via MPS) use different hardware; serially, each
waits for the other. OpenCV's decoder and PyTorch's kernels release Python's GIL, so a second thread really runs in
parallel. Overlap hides the shorter stage behind the longer one.

**Prediction.** The most it can hide is the shorter of the two stages: extraction, ≈ 0.26 s per clip, 0.79 s over the
benchmark. Relative to (a)+(c)+(e)+(f) at 12.66 s: ceiling **1 / (1 − 0.79 / 12.66) = 1.067×**. Expect less:
extraction also writes JPEGs (CPU work that competes with detection's CPU side: letterboxing, NMS, ByteTrack), and
the first frames can't overlap with anything.

**Measured.** Only in the ladder and interleaved runs (below), where stalls and drift dominate a sub-second effect:
ladder (g) on top of (a)+(c)+(e): 17.86 → 17.28 s; interleaved median 15.81 → 15.48 s. Both are inside the ±3 %
noise floor measured in (e), so: **no gain that this benchmark can resolve**, consistent with the 1.067× ceiling.
Accuracy unchanged (3/3 verdicts, 2.5 / 1.2 / 3.3 % in every run).

**In plain English.** Before, we unpacked every frame of the video and only then started the detector. Now the
detector starts on frame 1 while frame 2 is still being unpacked, like an assembly line. It can only save as much
time as the unpacking took, which was under a second for the whole benchmark.

---

## Accuracy fixes that touched per-frame code (Section 2, after the ladder)

The own-speed fixes (robust integrator `3821c52`, line-scan `bf861bc`, feature fit `edcd207`) changed code that runs
on every source frame. Measured so far, not estimated:

| Change | Measured | Source |
|---|---|---|
| Integrator: global bounded-acceleration fit instead of sequential outlier rejection | 8.48 ms -> 22.60 ms per call (median of 30, 207 steps; +14.1 ms, once per reconstruction) | `scripts/microbench/integrator.py`, Apple M5, macOS 26.6.2, **battery power** |

The end-to-end effect (line-scan resolution floor, corner detection per strip, the extra fallback fit, the OCR stage
at 14 frames per case) is **not measured yet**: `make bench` needs a plugged-in run to be comparable with the AC
numbers above. Until then no end-to-end figure in this file reflects these commits.

## Ladder and interleaved runs: what's robust and what isn't

**Sequential ladder** (`make bench-ladder`, commit `fb9e31a`, AC, `results/bench_L*_fb9e31a.md`): every
configuration back to back, bracketed by baselines. The closing baseline was **22 % slower** than the opening one
(26.55 vs 21.74 s, identical code and flags): the machine slowed over 35 minutes, so later configurations look worse
than they are. Several runs also had single-run stalls of 10–20 s.

**Interleaved** (`make bench-rr`, commit `2bd567b`, AC, `results/bench_rr_2bd567b.md`): every configuration once
per round, rotated, 5 rounds; speedup = median over rounds of baseline / config in the same round, so drift cancels.
Stalls still landed at random: the baseline's per-round totals ranged 21.1–37.8 s, and speedup ranges are wide.

**Open finding: intermittent ~10–25 s stalls.** Reproduced in the foreground on a plain baseline (3 runs in one
process: 7.37, 7.47, **17.11 s**, the extra ~9.5 s all inside reconstruction). Not priority (foreground), not
memory (peak < 2 GB of 24 GB). **Cause not yet confirmed**; what the evidence says so far:

- **Only on AC power.** A stall here means a run more than 4 s over its config's median. Across every recorded
  benchmark file it hit **15 of 345 per-clip runs on AC and 0 of 60 on battery**, plus 8 of 40 interleaved
  rounds (all AC). A dedicated reproduction on battery (`results/stall_32f3466.md`: 58 runs in one process,
  instrumented) also had **0 stalls**: reconstruction ran 2.45–3.22 s every time. With a 4.3 % stall rate,
  0 in 118 battery runs would happen by chance with probability ≈ 0.957¹¹⁸ ≈ 0.6 %.
- **It slows the whole run, not one call.** A stalled run is slow in every stage that runs during it. Two
  ladder examples (`results/bench_L0-baseline_fb9e31a.json`, rear-end run 0: 27.3 s total, reconstruction 15.1 s,
  detection 11.5 s; `bench_La-memframes`, left-turn run 3: 27.9 s, 14.1 s, 13.1 s) against about 2.5 s and 4 s
  normally. That points to the machine being slowed (CPU frequency, or contention from outside the process), not
  to code blocking.
- **Thermal pressure is the lead suspect, but not proven.** `pmset -g therm` never showed a warning, but macOS's
  unified log (`log show --predicate 'process == "thermalmonitord"'`) shows the thermal-pressure level changing
  between 1 and 3 about once a minute throughout the AC benchmarks (03:40–05:26 local), and no change at all
  during the battery reproduction. Stalls didn't line up one-to-one with level changes, though. All five ladder
  stalls fell between 04:14 and 04:20, while later level-2 periods (04:27–04:30, 04:33–04:36) had none.
- **Background Photos analysis ran during the AC benchmarks.** `mediaanalysisd` ("Evaluating all assets in
  Photo Library") logged ~130,000 lines over the AC benchmarks and 2 during the battery run. Its biggest burst
  (04:27–04:29) produced **no** stall, so it doesn't explain the timing on its own.
- **Ruled out by the instrumented runs** (`results/stall_32f3466.md`):
  - GC: longest pause 0.09 s, 0.6 s in total over 40 runs.
  - A pathological optical-flow frame: the longest single `calcOpticalFlowPyrLK` call was 27 ms over 16,560 calls.
    The stalls hit the same clips and frames that run normally about 96 % of the time, and the code is deterministic.
  - Slow I/O: the longest `imread` was 14 ms.
  - Swap: swapouts didn't change.
  - Lazy MPS kernel compilation: it happens once per process, and stalls hit run 3 or 4 of a warm process and
    reconstruction, which doesn't use the GPU.
  - Swap and I/O were only checked on battery, so they're not ruled out under the conditions that stall.
- **The earlier OpenCV/PyTorch thread-contention hypothesis is weakened.** Nothing about it depends on the power
  source.
- **Next:** `make diagnose-stall` on AC. It runs py-spy across 40 runs, takes a py-spy dump during any flagged
  stall, and records a live thermal-pressure log.

Until the cause is known, end-to-end totals carry this noise.

**Stage-level effects are consistent across all three run sets** (each optimisation only touches one stage, and the
stall rarely hits the same stage in both configurations being compared):

| Optimisation | Stage | Per-commit runs | Sequential ladder | Interleaved median |
|---|---|---|---|---|
| (b) MPS vs CPU | detection | 3.89× (battery) | 4.37× (drift) | not run |
| (c) single pass vs two passes | detection | 1.84× (12.01 → 6.53 s; crosses power) | 1.57× (13.35 → 8.50) | 1.87× (13.02 → 6.95) |
| (d) Neural Engine vs (c) | detection | 1.15× (6.53 → 5.69) | 1.46× (8.50 → 5.83) | 1.22× (6.95 → 5.67) |
| (f) own-motion at 0.5 scale | reconstruction | 1.60× (7.36 → 4.59) | 1.59× (7.88 → 4.96) | 1.54× (7.51 → 4.89) |
| (a), (e), (g) | | within noise | within noise | within noise |

**End-to-end.** Baseline → everything except Core ML ((a)+(c)+(e)+(f)+(g)): interleaved median **1.82×** (range
0.90–2.69 across rounds); sequential ladder **≥ 1.50×** (21.74 s at the start → 14.46 s near the end, a lower bound
because of the drift). **PENDING: a clean interleaved run on Sid's Mac (AC, nothing else running) before quoting a
single end-to-end number.** Until then, the honest statement is "≈ 1.5–1.8× end to end; detection 1.6–1.9× from
removing a duplicate network pass; own-motion 1.5–1.6× from downscaling".

## Summary

| Step | Predicted | Measured | Accuracy after | Status |
|---|---|---|---|---|
| (a) in-memory frames | 1.036× | 1.021× (detection −0.59 s) | unchanged | small, real in detection |
| (b) MPS vs CPU | 2.55× | 2.71× end to end, 3.89× detection | unchanged | the biggest factor (already the default) |
| (c) single YOLO pass | 1.35× | detection 1.6–1.9× | sweep 9/9 and 8/9 (baseline 9/9, 7/9) | adopt; fixed a double tracker update |
| (c) batching 4–16 | slower | slower at every size | unchanged | rejected (GPU already full) |
| (d) Core ML Neural Engine | 1.22× | detection 1.15–1.46× | one extra abstention at ±1.5 px | optional; GPU unit crashes |
| (e) vectorised projection | 1.0003× | within noise | identical | no-op, as predicted |
| (f) own-motion at 0.5× | ≈ 1.0× | reconstruction 1.5–1.6× | one extra abstention at ±3 px | optional; prediction was wrong |
| (g) pipelined stages | ≤ 1.067× | within noise | unchanged | no measurable gain |
