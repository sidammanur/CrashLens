# Experiment: the eval's simulated user calibrates on a frame with a near dash (not merged)

Branch `exp/calib-frame`, 2026-12-17. Do not merge as is.

**What it does** (`backend/scripts/eval_samples.py`: `dash_ahead_m`, `calibration_frame`): the simulated user in
`make eval` and the noise harness calibrates on frame 0 unless the nearest dash start it would click is more than 10 m
ahead. Then it uses the first frame in the next second with one 3-10 m ahead, as the calibration screen tells a real
user. It moves the calibration frame for four scenarios: cut-in / lane-change (12.4 m at frame 0), red-light-speeding
(14.6 m), rear-end-longer-gap (10.9 m) and turn-barely-crosses (10.8 m). The README's three samples are unchanged.

**Why it isn't merged:** wrong driver is the headline metric, and this raises it. Noise harness at `60e2f9e` (this fix,
with the lane-entry rule as published) against the published `fb8a29b` (correct / abstained / wrong, of 3,200):

| Noise | Published | With this fix |
|---|---|---|
| clicked/smooth ×1 | 604 / 2587 / 9 | 777 / 2405 / 18 |
| clicked/harsh ×1 | 579 / 2594 / 27 | 763 / 2424 / 13 |
| clicked/smooth ×2 | 671 / 2491 / 38 | 809 / 2351 / 40 |

**The failure: rear-end-longer-gap.** Its calibration frame moves from 0 to 1, and clicked/smooth wrong driver goes
0 → 12 of 200 (×2: 2 → 11). Every one of those trials charges B, the car ahead, with unsafe_lane_change: the new
calibration lets the noise model's range-dependent lateral bias carry B across a lane line more often. It improved
head-on (40 → 72 correct), red-light-speeding (93 → 200 correct), rear-end-weave (3 → 0 wrong) and lane-change (0 → 41
correct, 0 wrong).

**Before it can be merged:**
- The lead car in a rear-end must not be charged with a lane change from bias drift. That is the real problem
  (`facts.lane_change` / `lane_entry_margin` against range-dependent lateral bias).
- Re-run the harness and require wrong driver at or below the published figures on every row.

Full numbers: `docs/ui-audit/redesign/report-20261217-round3.md`; the run's files are in
`~/CrashLens-backups/superseded-60e2f9e/`.
