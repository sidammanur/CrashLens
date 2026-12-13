# Synthetic samples: own-speed error

- git: `42ace88`
- run: 2026-12-13T02:53:34+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 3.33 | 6.9 % | 6.5 | ego frames measured 57/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.58 | 5.9 % | 5.34 | ego frames measured 57/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 2.91 | 7.1 % | 6.32 | ego frames measured 55/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 2.94 | 6.9 % | red-light: 7.1 % (ego frames measured 55/69) |
| light=day | 3 | 2.94 | 6.9 % | red-light: 7.1 % (ego frames measured 55/69) |
| surface=dry | 3 | 2.94 | 6.9 % | red-light: 7.1 % (ego frames measured 55/69) |
| road=intersection_signal | 2 | 3.12 | 7.0 % | red-light: 7.1 % (ego frames measured 55/69) |
| road=multilane_road | 1 | 2.58 | 5.9 % | rear-end: 5.9 % (ego frames measured 57/69) |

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
| 0-10 m | 8 | 1.75 | 1.79 |
| 10-20 m | 51 | 1.89 | 2.0 |
| 20-40 m | 159 | 2.6 | 6.04 |
| 40-60 m | 49 | 11.97 | 15.97 |
