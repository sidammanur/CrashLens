# Synthetic samples: own-speed error

- git: `9dd5d33` (dirty tree)
- run: 2026-12-24T00:04:08+00:00 · `python scripts/eval_samples.py --noise 3 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| lane-change | light=day, surface=dry, road=multilane_road | 142 | 3.4 | 5.3 % | 9.78 | ego frames measured 25/69 |
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 3.78 | 7.4 % | 6.93 | ego frames measured 58/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.96 | 4.5 % | 4.57 | ego frames measured 56/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 3.23 | 9.0 % | 4.89 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 4 | 3.09 | 6.3 % | red-light: 9.0 % (ego frames measured 52/69) |
| light=day | 4 | 3.09 | 6.3 % | red-light: 9.0 % (ego frames measured 52/69) |
| surface=dry | 4 | 3.09 | 6.3 % | red-light: 9.0 % (ego frames measured 52/69) |
| road=intersection_signal | 2 | 3.5 | 8.2 % | red-light: 9.0 % (ego frames measured 52/69) |
| road=multilane_road | 2 | 2.68 | 4.9 % | lane-change: 5.3 % (ego frames measured 25/69) |

## Verdicts

**Wrong driver: 0/4** (must be 0) · correct 1 · abstained 3 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| lane-change | abstained | None |
| left-turn | abstained | None |
| rear-end | abstained | None |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 36 | 7.46 | 8.0 |
| 10-20 m | 98 | 2.63 | 7.53 |
| 20-40 m | 226 | 3.26 | 7.79 |
| 40-60 m | 49 | 10.2 | 14.03 |
