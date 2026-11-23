# CrashLens: from a dashcam clip to a fault split you can audit

> Skeleton. Fill each `[…]` from a results file in `results/` (name it, with its git SHA), never from memory.
> Anything not measured yet stays `[PENDING: …]`. Target length 1,500–2,500 words. Four problems, each told as:
> the problem, what we tried, what failed, what worked, and the number that proves it.

**Summary.** [Two sentences: what CrashLens does, and the one result that matters most, with its source file.
One sentence on what it is not: legal advice, or real-world-validated accuracy.]

---

## 1. Pixels to metres: the flat-road homography

**The problem.** [A dashcam gives pixels; speed and distance need metres. One camera, no depth sensor, unknown lens.]

**What we did.** [Four clicks on one lane, a 3×3 homography from a float64 direct linear transform. Why the bottom
centre of each box (the tyre contact point) and not its centre or top. Camera height and focal length recovered
from the homography and used as sanity checks. Corners snapped to paint.]

**What failed.** [Real failures from the git history, e.g. float32 imprecision at long range; band-row snapping
lowering accuracy (reverted).]

**The number.** Other-vehicle position error by distance, synthetic, ±1.5 px clicks: 0–10 m [ ] m, 10–20 m [ ] m,
20–40 m [ ] m, 40–60 m [ ] m (`results/eval_synthetic_noise1.5_seed{1,2,3}_a9beb29.md`; plots
`results/*_distance.png`). [Why error grows with distance: depth error ∝ Z² / (f · h).]

**Real world.** [PENDING: KITTI / OBD-II.]

---

## 2. Removing the camera car's own motion

**The problem.** [Everything in the frame moves because the camera moves; to measure the other car you first have to
measure your own.]

**What we did.** [Windowed Lucas-Kanade on road corners at the native frame rate, dropping corners that ride with the
camera (windshield reflections); bird's-eye ECC fallback; the line-scan speedometer (lane paint sliding toward the
camera, static content removed by a temporal median); plausibility gates; Kalman + RTS smoothing.]

**What failed.** [Sparse features on smooth asphalt; curbs reading as speed (fixed by staying on the lane);
reflections freezing the trackers (fixed by the line-scan).]

**The number.** Own-speed median error, synthetic: [ ] % at ±1.5 px, [ ] % at ±3 px
(`results/eval_synthetic_…_a9beb29.md`). KITTI OXTS: [PENDING]. OBD-II: [PENDING].

---

## 3. Why fault is a rules engine, not a neural network

**The problem.** [A fault percentage decides who gets paid. It has to be explainable, reproducible and disputable.]

**What we did.** [Measured facts with confidences → deterministic rules in `rules.yaml` citing Texas statutes → a
split with an uncertainty band. A split needs a primary violation; otherwise "insufficient evidence", never a fake
50/50. Disputing a fact recomputes the split live.]

**Why not a model.** [Same input, same answer; every point traces to a fact and a statute; nothing to train on
(no crashes labelled with real adjuster or court outcomes); a model's number can't be disputed line by line.]

**The number.** Synthetic verdicts: [ ]/9 at ±1.5 px, [ ]/9 at ±3 px; every miss is "insufficient evidence", none
charged the wrong driver (`results/eval_synthetic_noise3_seed{1,2,3}_a9beb29.md`).

---

## 4. The performance hunt

**The problem.** [Baseline seconds per clip and where the time went, from `docs/perf-notes.md` (baseline section).]

**The surprises** (each documented with its run in `docs/perf-notes.md`):
- [The profiler's biggest line was `torch.tensor` inside NMS: GPU time surfacing at the first CPU sync point.]
- [The detector ran YOLO twice per frame, and the "plain" pass secretly re-ran the tracker: a bug found by checking
  that an optimisation preserved outputs.]
- [Batching was slower at every size: one 1280-px frame already fills the GPU.]
- [The Neural Engine was 2× faster per frame alone, much less in the pipeline: Amdahl's p has to be the time on the
  critical path.]
- [Downscaling own-motion beat its prediction: Lucas-Kanade's cost was per-pixel pyramids, not per-corner work.]
- [The benchmark itself: 22 % drift over 35 minutes and intermittent ~10 s stalls, hence interleaved runs.]

**Predicted vs measured.** [Summary table from `docs/perf-notes.md`.]

**End to end.** [PENDING: clean interleaved run (`make bench-rr`) on AC with nothing else running.]

**Next.** [Custom Metal kernel for the bird's-eye warp + roofline analysis; scale-out across many clips; the stall
investigation.]

---

*Engineering project; not legal advice. Synthetic accuracy is not real-world accuracy.*
