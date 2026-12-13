# Synthetic samples: own-speed error

- git: `42ace88`
- run: 2026-12-13T02:54:06+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.8 | 1.0 % | 2.16 | ego frames measured 61/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 0.85 | 1.2 % | 2.54 | ego frames measured 58/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.86 | 2.3 % | 1.67 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 0.84 | 1.2 % | red-light: 2.3 % (ego frames measured 53/69) |
| light=day | 3 | 0.84 | 1.2 % | red-light: 2.3 % (ego frames measured 53/69) |
| surface=dry | 3 | 0.84 | 1.2 % | red-light: 2.3 % (ego frames measured 53/69) |
| road=intersection_signal | 2 | 0.83 | 1.6 % | red-light: 2.3 % (ego frames measured 53/69) |
| road=multilane_road | 1 | 0.85 | 1.2 % | rear-end: 1.2 % (ego frames measured 58/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 2 · abstained 1 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.0, 'B': 1.0} |
| rear-end | abstained | None |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.49 | 1.64 |
| 10-20 m | 51 | 1.15 | 3.42 |
| 20-40 m | 159 | 0.82 | 7.86 |
| 40-60 m | 49 | 17.13 | 23.62 |
