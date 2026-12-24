# Synthetic samples: own-speed error

- git: `9dd5d33`
- run: 2026-12-23T23:59:10+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| lane-change | light=day, surface=dry, road=multilane_road | 142 | 4.34 | 5.0 % | 11.72 | ego frames measured 19/69 |
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.17 | 4.4 % | 4.1 | ego frames measured 56/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.19 | 2.1 % | 5.18 | ego frames measured 55/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.26 | 3.6 % | 3.08 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 4 | 2.24 | 4.0 % | lane-change: 5.0 % (ego frames measured 19/69) |
| light=day | 4 | 2.24 | 4.0 % | lane-change: 5.0 % (ego frames measured 19/69) |
| surface=dry | 4 | 2.24 | 4.0 % | lane-change: 5.0 % (ego frames measured 19/69) |
| road=intersection_signal | 2 | 1.71 | 4.0 % | left-turn: 4.4 % (ego frames measured 56/69) |
| road=multilane_road | 2 | 2.76 | 3.5 % | lane-change: 5.0 % (ego frames measured 19/69) |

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
| 0-10 m | 36 | 3.42 | 4.17 |
| 10-20 m | 98 | 2.4 | 3.03 |
| 20-40 m | 226 | 1.23 | 3.58 |
| 40-60 m | 49 | 5.87 | 7.14 |
