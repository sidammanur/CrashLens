# Synthetic samples: own-speed error

- git: `9dd5d33` (dirty tree)
- run: 2026-12-24T00:01:55+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| lane-change | light=day, surface=dry, road=multilane_road | 142 | 9.06 | 15.4 % | 16.38 | ego frames measured 20/69 |
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.79 | 1.0 % | 2.23 | ego frames measured 57/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 0.92 | 1.0 % | 2.69 | ego frames measured 56/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.82 | 2.2 % | 1.57 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 4 | 2.9 | 1.6 % | lane-change: 15.4 % (ego frames measured 20/69) |
| light=day | 4 | 2.9 | 1.6 % | lane-change: 15.4 % (ego frames measured 20/69) |
| surface=dry | 4 | 2.9 | 1.6 % | lane-change: 15.4 % (ego frames measured 20/69) |
| road=intersection_signal | 2 | 0.8 | 1.6 % | red-light: 2.2 % (ego frames measured 53/69) |
| road=multilane_road | 2 | 4.99 | 8.2 % | lane-change: 15.4 % (ego frames measured 20/69) |

## Verdicts

**Wrong driver: 0/4** (must be 0) · correct 2 · abstained 2 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| lane-change | abstained | None |
| left-turn | correct | {'A': 0.0, 'B': 1.0} |
| rear-end | abstained | None |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 36 | 6.62 | 6.64 |
| 10-20 m | 98 | 4.04 | 6.55 |
| 20-40 m | 226 | 1.04 | 6.43 |
| 40-60 m | 49 | 16.2 | 22.31 |
