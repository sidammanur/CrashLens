# Synthetic samples: own-speed error

- git: `acc92f7`
- run: 2026-11-23T09:42:46+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.85 | 1.1 % | 5.58 | ego frames measured 47/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.77 | 0.5 % | 13.84 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.57 | 2.5 % | 14.67 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.4 | 1.1 % | red-light: 2.5 % (ego frames measured 53/69) |
| light=day | 3 | 1.4 | 1.1 % | red-light: 2.5 % (ego frames measured 53/69) |
| surface=dry | 3 | 1.4 | 1.1 % | red-light: 2.5 % (ego frames measured 53/69) |
| road=intersection_signal | 2 | 1.21 | 1.8 % | red-light: 2.5 % (ego frames measured 53/69) |
| road=multilane_road | 1 | 1.77 | 0.5 % | rear-end: 0.5 % (ego frames measured 43/69) |

## Verdicts

| Clip | Correct | Split |
|---|---|---|
| left-turn | True | {'A': 0.0, 'B': 1.0} |
| rear-end | True | {'A': 1.0, 'B': 0.0} |
| red-light | True | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.12 | 1.32 |
| 10-20 m | 51 | 0.78 | 2.06 |
| 20-40 m | 159 | 0.66 | 3.22 |
| 40-60 m | 49 | 4.78 | 6.76 |
