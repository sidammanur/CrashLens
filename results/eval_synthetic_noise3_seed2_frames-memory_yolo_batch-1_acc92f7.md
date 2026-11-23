# Synthetic samples: own-speed error

- git: `acc92f7`
- run: 2026-11-23T09:43:22+00:00 · `python scripts/eval_samples.py --noise 3 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 5.06 | 9.7 % | 10.56 | ego frames measured 45/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 5.67 | 14.7 % | 7.5 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 3.01 | 8.0 % | 6.13 | ego frames measured 46/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 4.58 | 9.7 % | rear-end: 14.7 % (ego frames measured 43/69) |
| light=day | 3 | 4.58 | 9.7 % | rear-end: 14.7 % (ego frames measured 43/69) |
| surface=dry | 3 | 4.58 | 9.7 % | rear-end: 14.7 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 4.04 | 8.8 % | left-turn: 9.7 % (ego frames measured 45/69) |
| road=multilane_road | 1 | 5.67 | 14.7 % | rear-end: 14.7 % (ego frames measured 43/69) |

## Verdicts

| Clip | Correct | Split |
|---|---|---|
| left-turn | False | None |
| rear-end | True | {'A': 1.0, 'B': 0.0} |
| red-light | True | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 4.31 | 4.65 |
| 10-20 m | 51 | 2.99 | 3.54 |
| 20-40 m | 159 | 3.69 | 3.88 |
| 40-60 m | 49 | 6.97 | 10.68 |
