# Sample dashcam clips with ground truth

Three synthetic crashes rendered in Blender from a camera mounted on vehicle A's windshield. Each folder has the two
files below. Pipeline scores live in `results/eval_synthetic_*` (stamped with git SHA and machine; `make eval`).

| File | What it is |
|---|---|
| `dashcam.mp4` | 8 s, 1280×720, 30 fps clip, as a dashcam would record it (impact at 5.0 s, with a camera jolt) |
| `truth.json` | The exact kinematics used to animate the clip (Scene schema + `meta`): the reference answer |

| Clip | What happens | Law that should apply |
|---|---|---|
| `left-turn` | A northbound at 40 mph in a 35; B (pickup) turns left across A's path. Both lights green. | B: failed to yield turning left (§ 545.152); A: mild speeding |
| `red-light` | A northbound on green at 35 mph; B (SUV) eastbound runs its red at 38 mph. | B: ran a red light (§ 544.007) |
| `rear-end` | A follows B at 45 mph about 1 s back on a 2-lane road; B brakes hard; A reacts late. | A: followed too closely (§ 545.062) |

The site's left-turn sample is a separate demo clip, `demo/left-turn` (the same turn hit later, at 5.6 s): with perfect
tracks the core `left-turn` clip falls short of the interrupted-turn test (docs/limitations.md). The demo is never
part of `make eval` or the fault trials, which read only the folders above and `expanded/`.

They are synthetic so the error can be **measured**. They are cleaner than real footage (no rain, glare, rolling
shutter, compression or lens distortion), so real-world error will be larger. Test on real clips before trusting it.

## Regenerate

```bash
backend/.venv/bin/python backend/scripts/scenarios.py                       # truth.json for each scenario
B=/Applications/Blender.app/Contents/MacOS/Blender
for s in left-turn red-light rear-end; do
  $B -b --python blender/render_dashcam.py -- samples/$s/truth.json samples/$s/dashcam.mp4
done
```

## Score the pipeline

```bash
backend/.venv/bin/python backend/scripts/eval_samples.py --noise 1.5        # all clips
```

The evaluator runs the real API in-process: upload → ingest (automatic impact time) → frames → YOLO11 + ByteTrack
→ calibration → reconstruction → facts → verdict. The four calibration clicks are where a user would click (the
nearest full dash cycle of A's lane), computed from the known camera, plus Gaussian pixel noise (`--noise`, default
1.5 px) to imitate a person. It reports:

- **Trajectory error:** A's speed error, B's speed error, and B's position relative to A (independent of how the
  scene is placed on the road template), over the frames before impact where B is within 60 m.
- **Impact time error** against the true first contact.
- **Fact check:** the same fact extractor run on the ground-truth tracks, compared fact by fact (speeds, light
  state at the stop line, left turn, time-to-collision, following gap, braking onset, could-avoid, impact type),
  with missing and spurious facts listed.
- **Verdict:** the fault split and the rules that fired.

## Latest results

Verdict check across simulated users: 3 click-noise seeds × 2 noise levels per clip (`eval_samples.py --noise N --seed S`).
Errors are medians over the 3 seeds; the range is in brackets.

| Clip | Clicks | Correct verdict | Fault split (median) | A speed error | B speed error | B position error | Impact time error | Fact mismatches |
|---|---|---|---|---|---|---|---|---|
| Left turn | ±1.5 px | 3/3 | A 11% / B 89% | 4.3% (0.8–7.1) | 1.8 m/s (0.6–1.9) | 1.2 m (0.8–1.4) | 0.05 s (0.04–0.05) | 0 |
| Left turn | ±3.0 px | 3/3 | A 13% / B 87% | 6.6% (1.0–10.6) | 1.9 m/s (1.6–1.9) | 1.1 m (1.1–3.4) | 0.06 s (0.05–0.06) | 0 |
| Red light | ±1.5 px | 3/3 | A 0% / B 100% | 4.0% (1.1–8.1) | 2.3 m/s (1.2–3.8) | 4.3 m (1.3–4.7) | 0.04 s (0.03–0.06) | 0 |
| Red light | ±3.0 px | 3/3 | A 0% / B 100% | 6.4% (2.1–12.6) | 3.8 m/s (2.2–8.5) | 5.3 m (4.8–9.5) | 0.05 s (0.01–0.08) | 1 |
| Rear-end | ±1.5 px | 3/3 | A 100% / B 0% | 6.2% (1.3–9.3) | 1.2 m/s (0.5–1.5) | 1.3 m (0.5–2.4) | 0.05 s (0.05–0.09) | 0 |
| Rear-end | ±3.0 px | 3/3 | A 100% / B 0% | 8.4% (7.2–10.1) | 1.5 m/s (1.4–2.6) | 2.8 m (2.1–3.8) | 0.24 s (0.07–0.30) | 1 |

Truth: left turn A 40 mph in a 35 (so a small speeding share for A is correct), B turns across A's path on green;
red light B runs its red; rear-end A follows ~1.0 s back and hits B as it brakes.

**What this shows.** With normal clicking (±1.5 px) every run charges the right driver under the right statute
and every fact the rules use matches the truth (light state, left turn, following gap, braking, could-avoid,
impact type). With sloppy clicking (±3 px) the verdicts still hold, speeds drift to ~10–13 % and two minor
braking facts slip; a badly placed rectangle is flagged in the quality panel (implausible camera height or the
camera pointing off the lane) and lowers the confidence. The largest trajectory error is the crossing car in the
red-light clip while it is far away (depth error grows with distance squared); facts only use samples the
tracker is confident about, so it doesn't reach the verdict.

**Limits.** These clips are clean renders: no rain, glare, night, motion blur, rolling shutter, compression or
lens distortion, and the lane lines are crisp. Real footage will be noisier; validate on real clips.

## Real clips (not included)

Two real dashcam crashes were used during development (an oncoming left turn at a signalised intersection and a
highway rear-end). They are not our recordings and we can't redistribute them, so they are not in this repo or its
history. `backend/crashlens/known_clips.py` still recognises them by SHA-256 and serves a hand-checked
reconstruction, because the automatic reconstruction isn't reliable on them yet (no lane dashes, windshield
reflections, 640×360). Those results are hand-checked, not measured, and are not counted in any accuracy number.

To test with your own clip:

1. Use footage you recorded or have rights to. Blur plates and faces before sharing anything.
2. `make dev`, upload the clip, confirm the impact time, then drag the four corners onto one lane where the dashes
   are visible (or use the lane-width-only mode on roads without dashes) and tap the other car.
3. For measured accuracy, log your own speed while recording with an OBD-II logger and score it with
   `backend/scripts/eval_obd.py` (see the main README, "Validation").
