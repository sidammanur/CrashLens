# Synthetic samples: own-speed error

- git: `42ace88`
- run: 2026-12-13T02:55:43+00:00 · `python scripts/eval_samples.py --noise 3 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.86 | 1.4 % | 2.23 | ego frames measured 61/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.66 | 4.0 % | 3.88 | ego frames measured 52/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.45 | 3.5 % | 3.23 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.32 | 3.5 % | rear-end: 4.0 % (ego frames measured 52/69) |
| light=day | 3 | 1.32 | 3.5 % | rear-end: 4.0 % (ego frames measured 52/69) |
| surface=dry | 3 | 1.32 | 3.5 % | rear-end: 4.0 % (ego frames measured 52/69) |
| road=intersection_signal | 2 | 1.16 | 2.5 % | red-light: 3.5 % (ego frames measured 52/69) |
| road=multilane_road | 1 | 1.66 | 4.0 % | rear-end: 4.0 % (ego frames measured 52/69) |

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
| 0-10 m | 8 | 2.94 | 3.0 |
| 10-20 m | 51 | 2.67 | 4.45 |
| 20-40 m | 159 | 2.35 | 11.47 |
| 40-60 m | 49 | 26.34 | 36.95 |
