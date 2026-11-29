# Synthetic samples: own-speed error

- git: `3821c52`
- run: 2026-11-29T05:33:46+00:00 · `python scripts/eval_samples.py --noise 3 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 5.12 | 9.8 % | 10.9 | ego frames measured 56/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 5.25 | 10.9 % | 12.04 | ego frames measured 41/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 3.18 | 8.8 % | 5.59 | ego frames measured 51/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 4.52 | 9.8 % | rear-end: 10.9 % (ego frames measured 41/69) |
| light=day | 3 | 4.52 | 9.8 % | rear-end: 10.9 % (ego frames measured 41/69) |
| surface=dry | 3 | 4.52 | 9.8 % | rear-end: 10.9 % (ego frames measured 41/69) |
| road=intersection_signal | 2 | 4.15 | 9.3 % | left-turn: 9.8 % (ego frames measured 56/69) |
| road=multilane_road | 1 | 5.25 | 10.9 % | rear-end: 10.9 % (ego frames measured 41/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 1 · abstained 2 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | abstained | None |
| rear-end | abstained | None |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 4.58 | 4.89 |
| 10-20 m | 51 | 2.98 | 3.89 |
| 20-40 m | 159 | 3.61 | 3.83 |
| 40-60 m | 49 | 7.66 | 9.69 |
