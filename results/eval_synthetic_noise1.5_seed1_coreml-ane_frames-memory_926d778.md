# Synthetic samples: own-speed error

- git: `926d778`
- run: 2026-11-23T09:52:10+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.12 | 2.5 % | 3.77 | ego frames measured 48/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.4 | 3.4 % | 3.75 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.31 | 1.3 % | 14.46 | ego frames measured 54/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.28 | 2.5 % | rear-end: 3.4 % (ego frames measured 43/69) |
| light=day | 3 | 1.28 | 2.5 % | rear-end: 3.4 % (ego frames measured 43/69) |
| surface=dry | 3 | 1.28 | 2.5 % | rear-end: 3.4 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 1.22 | 1.9 % | left-turn: 2.5 % (ego frames measured 48/69) |
| road=multilane_road | 1 | 1.4 | 3.4 % | rear-end: 3.4 % (ego frames measured 43/69) |

## Verdicts

| Clip | Correct | Split |
|---|---|---|
| left-turn | True | {'A': 0.07514450867052024, 'B': 0.9248554913294798} |
| rear-end | True | {'A': 1.0, 'B': 0.0} |
| red-light | True | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.17 | 1.41 |
| 10-20 m | 51 | 1.16 | 2.21 |
| 20-40 m | 159 | 1.26 | 3.45 |
| 40-60 m | 49 | 5.25 | 6.86 |
