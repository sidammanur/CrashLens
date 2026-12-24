# Synthetic samples: own-speed error

- git: `9dd5d33` (dirty tree)
- run: 2026-12-24T00:07:00+00:00 · `python scripts/eval_samples.py --noise 3 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| lane-change | light=day, surface=dry, road=multilane_road | 142 | 11.83 | 28.8 % | 22.41 | ego frames measured 21/69 |
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.86 | 1.2 % | 2.23 | ego frames measured 58/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.94 | 4.4 % | 4.44 | ego frames measured 55/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.42 | 3.4 % | 2.84 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 4 | 4.01 | 3.9 % | lane-change: 28.8 % (ego frames measured 21/69) |
| light=day | 4 | 4.01 | 3.9 % | lane-change: 28.8 % (ego frames measured 21/69) |
| surface=dry | 4 | 4.01 | 3.9 % | lane-change: 28.8 % (ego frames measured 21/69) |
| road=intersection_signal | 2 | 1.14 | 2.3 % | red-light: 3.4 % (ego frames measured 53/69) |
| road=multilane_road | 2 | 6.88 | 16.6 % | lane-change: 28.8 % (ego frames measured 21/69) |

## Verdicts

**Wrong driver: 0/4** (must be 0) · correct 0 · abstained 4 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| lane-change | abstained | None |
| left-turn | abstained | None |
| rear-end | abstained | None |
| red-light | abstained | None |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 36 | 9.25 | 10.64 |
| 10-20 m | 98 | 5.49 | 11.3 |
| 20-40 m | 226 | 2.55 | 10.55 |
| 40-60 m | 49 | 25.43 | 35.66 |
