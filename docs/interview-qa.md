# Interview Q&A: the performance work

Five questions an interviewer is likely to ask about `docs/perf-notes.md`. Try each one out loud before opening the
answer. Every number names the file it comes from. Machine for all of them: Apple M5 (4P+6E CPU, 10-core GPU,
24 GB), macOS 26.6.2.

---

### 1. Why was ByteTrack updating twice per frame, and how did the output-equivalence check reveal it?

<details>
<summary>Answer</summary>

**The bug.** The original detector called `model.track()` and then `model.predict()` on every frame, intending
the second call to return raw, untracked boxes. But Ultralytics' `track()` registers its tracking callbacks on the
model's **shared predictor** object, and they stay attached (registered twice, in fact). So the "plain"
`predict()` also ran the tracker's update: two ByteTrack updates per frame, and the "raw" boxes were really
tracker-filtered boxes.

**How it surfaced.** Before trusting optimisation (c) (one network pass feeding a standalone ByteTrack), I checked
that it produced the same detections as the old two-pass code. It didn't, so I instrumented the old path instead of
assuming my new code was wrong. In a 40-frame test the tracker's frame counter reached **50, not 40**, and **25 of
the 40 "untracked" results carried track ids**. Raw detections can't have ids, so the second pass was going
through the tracker.

**Why it matters.** It's the case for equivalence checks: the optimisation was only "safe" relative to a baseline
that was itself wrong. Because outputs were no longer bit-identical, I re-ran the full click-noise sweep instead of a
single eval. Accuracy held or improved: ±1.5 px clicks 9/9 verdicts (baseline 9/9); ±3 px **8/9 vs the baseline's
7/9** (one abstention recovered).

Source: `docs/perf-notes.md`, entry (c); `results/eval_synthetic_noise{1.5,3}_seed{1,2,3}_frames-memory_yolo_batch-1_acc92f7.md`
vs `results/eval_synthetic_noise{1.5,3}_seed{1,2,3}_a9beb29.md`.
</details>

---

### 2. Why were batches of 4–16 slower than batch 1 here?

<details>
<summary>Answer</summary>

Batching helps when each call has fixed overhead (Python pre/post-processing, kernel launches, CPU-GPU sync) and the
GPU sits idle between small calls. Neither holds here. A YOLO11s pass on one 1280×720 frame (letterboxed to
736×1280, ~29 GFLOPs) **already fills the 10-core GPU**, so there's no idle capacity for a batch to use. A larger
batch only adds work the GPU can't parallelise further: letterboxing and stacking N large tensors, more memory
traffic, a bigger working set, and post-processing that has to wait for the whole batch.

I predicted this before the full run. A microbenchmark (64 frames, median of 5) measured **24.4 / 25.2 / 26.1 / 26.5 /
27.2 ms per frame at batch 1 / 2 / 4 / 8 / 16**: per-frame cost rises with batch size. The pipeline agreed. Detection
took **6.53 s at batch 1, against 7.10 / 7.48 / 7.22 s at batch 4 / 8 / 16**, and peak memory rose from 1863 to
1928–1994 MB. Batch 1 is the setting; the switch stays for hardware with more headroom, such as small frames or a
bigger GPU.

Source: `docs/perf-notes.md`, entry (c); `results/bench_c-batch{1,4,8,16}_acc92f7.md` (AC power).
</details>

---

### 3. Why did (a), (e) and (g) gain nothing? Answer in Amdahl terms, with each stage's measured share of total time.

<details>
<summary>Answer</summary>

Amdahl: speeding up a fraction *p* of the run by *s* gives 1 / ((1 − p) + p/s), and removing it entirely caps out at
1 / (1 − p). All three targeted a tiny *p*:

| Change | What it sped up | Measured share *p* | Ceiling 1/(1−p) | Measured |
|---|---|---|---|---|
| (a) frames kept in memory | JPEG re-decoding (≈ 0.75 s: decodes inside detection, mask and light code) | 3.5 % of 21.55 s | 1.036× | 1.021× (detection −0.59 s, real; total within noise) |
| (e) vectorised projection | `measure_other` (≈ 4 ms per benchmark) | 0.025 % of 15.73 s | 1.0003× | within noise |
| (g) pipelined decode + detect | the overlap of extraction with detection (≈ 0.79 s) | 6.2 % of 12.66 s | 1.067× | within noise (17.86 → 17.28 s ladder; 15.81 → 15.48 s interleaved) |

Where the time actually went at baseline: **detection 59.1 %, reconstruction 34.4 %**, extract_frames 3.5 %,
ingest 2.3 %, facts 0.0 %.

The benchmark's measured noise floor is **about ±3 %** of the total (the same config measured 15.73 and 15.81 s on two
commits). Every one of these ceilings is at or below that. (e) is the cleanest example: a **60× speedup of the
operation** (677 → 11 µs per 70 boxes) that can't move the total, because the operation was never on the profile.
(a) and (g) also landed under their ceilings for the same reason. Some of the decode they removed or overlapped was
already overlapping with asynchronous GPU work, so it wasn't fully on the critical path.

Source: `docs/perf-notes.md` (Baseline, (a), (e), (g)); `results/bench_baseline_a41d100.md`,
`results/bench_a-memframes_a8c7ab3.md`, `results/bench_e-vecproj_25a3845.md` + `results/bench_c-batch1-ref_25a3845.md`,
`results/bench_L*_fb9e31a.md`, `results/bench_rr_2bd567b.md`.
</details>

---

### 4. Why did half-resolution own-motion beat its prediction, while Core ML fell short of its microbenchmark?

<details>
<summary>Answer</summary>

Both microbenchmarks measured the operation **in isolation**, and the real pipeline differed in opposite directions.

**Half-resolution own-motion (f): predicted ≈ 1.0×, measured reconstruction 1.60× (7.36 → 4.59 s).** My model
was that Lucas-Kanade's cost is per corner, so it wouldn't shrink. I also expected the half-resolution tracker to
reject more windows (0/9 accepted in the microbenchmark), pushing work onto the slower full-resolution ECC
fallback. A profile inside the pipeline showed both assumptions were wrong:
- LK's cost is dominated by **building image pyramids and gradients, which is per-pixel work**. A quarter of the
  pixels gave LK 0.80 → 0.22 s (3.6×), CLAHE 0.56 → 0.13 s (4.3×) and corner detection 4×.
- In the real pipeline, with the hood mask and real clicks, almost all windows still passed. ECC fallback calls only
  went from 16 to 21.

So the expensive part scaled with area, and the fallback I feared barely happened.

**Core ML on the Neural Engine (d): microbenchmark 2.09× per frame (25.7 → 12.3 ms), predicted 1.22× total,
measured 1.09× (15.73 → 14.42 s).** The microbenchmark timed back-to-back `predict()` calls, where each MPS call
waits for the GPU queue to drain. Inside the pipeline, PyTorch-MPS runs **asynchronously**: the GPU works while the
CPU letterboxes the next frame and runs NMS and ByteTrack. So MPS's cost on the critical path was well under 25.7 ms,
and there was less for the Neural Engine to win. The whole detection stage went 31 → 27 ms per frame, not 31 → 18.

**The common lesson.** Amdahl's *p* has to be the time an operation spends **on the critical path of the real
workload**, not its standalone time. Overlap shrinks *p* (Core ML); per-pixel cost hiding in an operation I
thought was per-feature grows *s* (half resolution). Profile the hotspot inside the pipeline before trusting a
microbenchmark of it.

Source: `docs/perf-notes.md`, entries (d) and (f); `results/bench_d-coreml-ane_926d778.md`,
`results/bench_f-ego0.5_e595eff.md`; interleaved confirmation in `results/bench_rr_2bd567b.md` (reconstruction
7.51 → 4.89 s, 1.54×; detection 6.95 → 5.67 s, 1.22×).
</details>

---

### 5. Why can't the per-stage speedups (3.89×, 1.6–1.9×, 1.5–1.6×) be multiplied into an end-to-end number?

<details>
<summary>Answer</summary>

Three separate reasons:

1. **3.89× isn't part of the baseline → optimised path at all.** It's MPS vs a CPU counterfactual. The original
   code already ran on MPS, so the baseline already has it. Including it would claim a speedup the project
   didn't deliver.
2. **Stage speedups only apply to their stage's share** (Amdahl). 1.6–1.9× applies to detection and 1.5–1.6× to
   reconstruction; the rest of the run is untouched. Multiplying (1.87 × 1.54 ≈ 2.9×) treats each as if it sped up
   the whole run. Applied to the interleaved run's baseline stage medians (detection 16.39 s, reconstruction 7.83 s,
   extraction 0.82 s, other ≈ 1.51 s, total 26.55 s), the stage speedups give ≈ 16.39 / 1.87 + 7.83 / 1.54 + 0.82 +
   1.51 ≈ 16.2 s, i.e. **≈ 1.64× end to end**. That's arithmetic on measured medians, not a measurement.
3. **Interactions and noise.** The stages share CPU cores, memory bandwidth and heat, so speeding one changes the
   others. And the end-to-end measurement itself is noisy: the measured interleaved median is **1.82× with a
   per-round range of 0.90–2.69×**. The baseline's per-round totals ranged 21.1–37.8 s because intermittent stalls
   landed on random runs. A median above the arithmetic estimate is a sign that stalls inflated the baseline side.

That's why the only quotable end-to-end number is a clean interleaved run (`make bench-rr` on AC, nothing else
running), which is still **pending**.

Source: `docs/perf-notes.md` (b, c, f, and "Ladder and interleaved runs"); `results/bench_b-{mps,cpu}_589ec4a.md`,
`results/bench_rr_2bd567b.md`; `docs/resume-numbers.md` (end-to-end row: not quotable).
</details>
