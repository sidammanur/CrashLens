# Synthetic samples: own-speed error

- git: `a9beb29`
- run: 2026-11-23T08:54:31+00:00 · `python scripts/eval_samples.py --noise 3 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 5.04 | 9.7 % | 10.56 | ego frames measured 46/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 5.45 | 14.4 % | 7.44 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 3.01 | 8.0 % | 6.14 | ego frames measured 46/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 4.5 | 9.7 % | rear-end: 14.4 % (ego frames measured 43/69) |
| light=day | 3 | 4.5 | 9.7 % | rear-end: 14.4 % (ego frames measured 43/69) |
| surface=dry | 3 | 4.5 | 9.7 % | rear-end: 14.4 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 4.03 | 8.8 % | left-turn: 9.7 % (ego frames measured 46/69) |
| road=multilane_road | 1 | 5.45 | 14.4 % | rear-end: 14.4 % (ego frames measured 43/69) |

## Verdicts

| Clip | Correct | Split |
|---|---|---|
| left-turn | False | None |
| rear-end | False | None |
| red-light | True | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 4.48 | 4.69 |
| 10-20 m | 51 | 3.14 | 3.97 |
| 20-40 m | 159 | 3.57 | 3.86 |
| 40-60 m | 49 | 7.55 | 9.76 |
