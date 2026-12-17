# Changelog

## 2026-12-17

- **Published wrong-driver rate (noise harness), clicked calibration, smooth noise: 9 → 6 of 3,200 trials
  (0.28 % → 0.19 %).**
  - Not a fault-rule change. The corner snapping by paint colour and shape (`c400a87`, its crash fix `23d4ab2`) changed
    the calibrations the harness's simulated user produces, and the harness wasn't re-run when it landed. The
    published figures were from `fb8a29b`, before it.
  - The current figures (`results/fault_noise_45e2753`, identical on all 153 rows to `23d4ab2`) are pinned by
    `backend/tests/snapshots/fault_noise_rows.json`.
  - Of the 51 changed rows, 31 are improvements and 20 are not: 9 rows with more wrong-driver trials, all rear-end
    scenarios where the car ahead is charged with an unsafe lane change, and 11 with 1-3 fewer correct trials of 200.
  - The rear-end charge is published as a known limitation and is P0 in `docs/tracking-after-main.md`. Details:
    `docs/harness-drift-20261217.md`.
