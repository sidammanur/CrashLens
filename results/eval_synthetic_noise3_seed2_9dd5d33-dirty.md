# Synthetic samples: own-speed error

- git: `9dd5d33` (dirty tree)
- run: 2026-12-24T00:05:50+00:00 · `python scripts/eval_samples.py --noise 3 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| lane-change | light=day, surface=dry, road=multilane_road | 142 | 20.53 | 38.0 % | 33.05 | ego frames measured 29/69 |
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 5.16 | 10.8 % | 9.98 | ego frames measured 53/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 6.02 | 14.9 % | 21.37 | ego frames measured 52/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 5.3 | 13.8 % | 10.47 | ego frames measured 51/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 4 | 9.25 | 14.4 % | lane-change: 38.0 % (ego frames measured 29/69) |
| light=day | 4 | 9.25 | 14.4 % | lane-change: 38.0 % (ego frames measured 29/69) |
| surface=dry | 4 | 9.25 | 14.4 % | lane-change: 38.0 % (ego frames measured 29/69) |
| road=intersection_signal | 2 | 5.23 | 12.3 % | red-light: 13.8 % (ego frames measured 51/69) |
| road=multilane_road | 2 | 13.28 | 26.4 % | lane-change: 38.0 % (ego frames measured 29/69) |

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
| 0-10 m | 36 | 12.53 | 14.13 |
| 10-20 m | 98 | 5.45 | 11.92 |
| 20-40 m | 226 | 4.89 | 10.1 |
| 40-60 m | 49 | 21.25 | 29.18 |
