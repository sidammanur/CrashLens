# Synthetic samples: own-speed error

- git: `42ace88`
- run: 2026-12-13T02:54:38+00:00 · `python scripts/eval_samples.py --noise 3 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 3.94 | 8.5 % | 6.77 | ego frames measured 60/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.94 | 4.6 % | 4.16 | ego frames measured 56/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 3.29 | 9.1 % | 5.17 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 3.06 | 8.5 % | red-light: 9.1 % (ego frames measured 52/69) |
| light=day | 3 | 3.06 | 8.5 % | red-light: 9.1 % (ego frames measured 52/69) |
| surface=dry | 3 | 3.06 | 8.5 % | red-light: 9.1 % (ego frames measured 52/69) |
| road=intersection_signal | 2 | 3.62 | 8.8 % | red-light: 9.1 % (ego frames measured 52/69) |
| road=multilane_road | 1 | 1.94 | 4.6 % | rear-end: 4.6 % (ego frames measured 56/69) |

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
| 0-10 m | 8 | 2.15 | 2.21 |
| 10-20 m | 51 | 2.25 | 2.59 |
| 20-40 m | 159 | 2.94 | 5.02 |
| 40-60 m | 49 | 10.27 | 14.18 |
