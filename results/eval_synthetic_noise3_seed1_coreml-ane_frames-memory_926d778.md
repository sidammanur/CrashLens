# Synthetic samples: own-speed error

- git: `926d778`
- run: 2026-11-23T09:53:12+00:00 · `python scripts/eval_samples.py --noise 3 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.9 | 4.2 % | 2.92 | ego frames measured 48/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.42 | 5.7 % | 5.04 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.51 | 1.5 % | 13.93 | ego frames measured 54/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.94 | 4.2 % | rear-end: 5.7 % (ego frames measured 43/69) |
| light=day | 3 | 1.94 | 4.2 % | rear-end: 5.7 % (ego frames measured 43/69) |
| surface=dry | 3 | 1.94 | 4.2 % | rear-end: 5.7 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 1.71 | 2.9 % | left-turn: 4.2 % (ego frames measured 48/69) |
| road=multilane_road | 1 | 2.42 | 5.7 % | rear-end: 5.7 % (ego frames measured 43/69) |

## Verdicts

| Clip | Correct | Split |
|---|---|---|
| left-turn | True | {'A': 0.10112359550561796, 'B': 0.898876404494382} |
| rear-end | True | {'A': 1.0, 'B': 0.0} |
| red-light | True | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.84 | 1.95 |
| 10-20 m | 51 | 2.04 | 2.61 |
| 20-40 m | 159 | 2.71 | 4.36 |
| 40-60 m | 49 | 6.76 | 8.66 |
