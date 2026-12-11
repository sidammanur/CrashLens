# Synthetic samples: own-speed error

- git: `d0f7b0b`
- run: 2026-12-10T23:58:49+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.34 | 0.5 % | 1.48 | ego frames measured 61/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 0.94 | 1.4 % | 3.07 | ego frames measured 57/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.43 | 1.0 % | 1.31 | ego frames measured 54/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 0.57 | 1.0 % | rear-end: 1.4 % (ego frames measured 57/69) |
| light=day | 3 | 0.57 | 1.0 % | rear-end: 1.4 % (ego frames measured 57/69) |
| surface=dry | 3 | 0.57 | 1.0 % | rear-end: 1.4 % (ego frames measured 57/69) |
| road=intersection_signal | 2 | 0.39 | 0.8 % | red-light: 1.0 % (ego frames measured 54/69) |
| road=multilane_road | 1 | 0.94 | 1.4 % | rear-end: 1.4 % (ego frames measured 57/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.06223246624958839, 'B': 0.9377675337504117} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.23 | 1.36 |
| 10-20 m | 51 | 0.81 | 2.16 |
| 20-40 m | 159 | 0.68 | 3.56 |
| 40-60 m | 49 | 7.16 | 9.86 |
