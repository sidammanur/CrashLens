# Synthetic samples: own-speed error

- git: `acc92f7`
- run: 2026-11-23T09:43:04+00:00 · `python scripts/eval_samples.py --noise 3 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.87 | 4.2 % | 2.84 | ego frames measured 48/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.42 | 5.7 % | 5.19 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.5 | 1.5 % | 13.84 | ego frames measured 54/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.93 | 4.2 % | rear-end: 5.7 % (ego frames measured 43/69) |
| light=day | 3 | 1.93 | 4.2 % | rear-end: 5.7 % (ego frames measured 43/69) |
| surface=dry | 3 | 1.93 | 4.2 % | rear-end: 5.7 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 1.69 | 2.9 % | left-turn: 4.2 % (ego frames measured 48/69) |
| road=multilane_road | 1 | 2.42 | 5.7 % | rear-end: 5.7 % (ego frames measured 43/69) |

## Verdicts

| Clip | Correct | Split |
|---|---|---|
| left-turn | True | {'A': 0.09859154929577466, 'B': 0.9014084507042254} |
| rear-end | True | {'A': 1.0, 'B': 0.0} |
| red-light | True | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.85 | 1.96 |
| 10-20 m | 51 | 2.06 | 2.64 |
| 20-40 m | 159 | 2.78 | 4.26 |
| 40-60 m | 49 | 6.1 | 7.59 |
