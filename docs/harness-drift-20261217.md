# Noise-harness drift since the published fb8a29b run: bisect and row classification (2026-12-17)

**The commit.** `c400a87` ("calibration: snap corners onto paint by colour and shape"), completed by `23d4ab2` (a
crash fix in the same snapping).
- `5e2011c`, the commit before `c400a87`, reproduces the published `fb8a29b` file on all 153 rows. So does `fb8a29b`
  itself, re-run today: the environment hasn't drifted.
- `c400a87` changes the rows, and 6 scenarios crash there ("argmax of an empty sequence", fixed in `23d4ab2`).
- `23d4ab2` is identical to the current code (`45e2753`) on all 153 rows.
- The commits after it (plausibility, UI, this round's work) change no row.

**Why the published figures were stale.** After `c400a87`, the sweep and the KITTI/AV2 evals were re-run (`7ab6d09`)
and the README updated (`7937526`), but the noise harness was not. `resume-numbers.md` still cites `fb8a29b`.

**Classification of the 51 changed rows** (published → current; c = correct (low-confidence), a = abstained,
w = wrong driver (low-confidence)):
- **Neutral** (same verdict counts, only the confidence moved): **0 rows**.
- **Intended** (wrong driver not up, correct not down, at least one better): **31 rows**.
  - 6 of the 9 "all (16)" rows, including clicked/smooth ×1 (c604 w9 → c733 w6) and clicked/harsh (c579 w27 → c711
    w10).
  - head-on: 6 rows, correct up to +34.
  - red-light-speeding: 9 rows, correct roughly doubled.
  - rear-end-weave: 3 rows, wrong down to 0.
- **Unintended** (wrong driver up, or correct down: trials the old code got right): **20 rows**.
  - Wrong driver up, on 9 rows:
    - "all" auto/harsh 44 → 47, auto/smooth ×2 48 → 49, clicked/smooth ×2 38 → 39
    - rear-end-drift +3, +1, +1
    - rear-end-longer-gap +1, and clicked ×2 2 → 10
    - rear-end low-confidence 6 → 7
  - Correct down, wrong not up, on 11 rows (1-3 trials of 200 each, all now abstaining): left-turn ×4, left-turn-late
    ×2, turn-barely-crosses, lane-change auto ×2, and rear-end-weave ×3. On those weave rows correct fell but wrong
    fell more (17 → 0, 3 → 0, 16 → 8).

**Every extra wrong-driver trial is in a rear-end scenario,** where B (the car ahead) gets unsafe_lane_change. That's
the same weakness as the reverted lane-entry change and the calibration-frame experiment
(`docs/tracking-after-main.md`, `docs/exp-calib-frame.md`).

**Per the instruction, nothing is published:** no README, landing or `resume-numbers.md` change, no snapshot test, no
CI change. Full table: `~/CrashLens-backups/lanes-fix-20261217/harness-drift-classification.txt`. Run files:
`~/CrashLens-backups/lanes-fix-20261217/fault_noise_{fb8a29b,5e2011c,c400a87,cc838e9,b62844b,23d4ab2}.*`.
