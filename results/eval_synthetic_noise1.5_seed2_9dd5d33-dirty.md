# Synthetic samples: own-speed error

- git: `9dd5d33` (dirty tree)
- run: 2026-12-24T00:00:25+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| lane-change | light=day, surface=dry, road=multilane_road | 142 | 14.39 | 31.3 % | 33.94 | ego frames measured 29/69 |
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 3.37 | 7.0 % | 6.58 | ego frames measured 55/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.64 | 6.1 % | 5.43 | ego frames measured 58/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 2.9 | 7.1 % | 6.18 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 4 | 5.83 | 7.0 % | lane-change: 31.3 % (ego frames measured 29/69) |
| light=day | 4 | 5.83 | 7.0 % | lane-change: 31.3 % (ego frames measured 29/69) |
| surface=dry | 4 | 5.83 | 7.0 % | lane-change: 31.3 % (ego frames measured 29/69) |
| road=intersection_signal | 2 | 3.13 | 7.0 % | red-light: 7.1 % (ego frames measured 53/69) |
| road=multilane_road | 2 | 8.52 | 18.7 % | lane-change: 31.3 % (ego frames measured 29/69) |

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
| 0-10 m | 36 | 7.83 | 9.13 |
| 10-20 m | 98 | 2.75 | 7.93 |
| 20-40 m | 226 | 2.9 | 8.51 |
| 40-60 m | 49 | 12.08 | 16.11 |
