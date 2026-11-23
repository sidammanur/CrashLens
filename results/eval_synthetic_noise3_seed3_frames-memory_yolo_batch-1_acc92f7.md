# Synthetic samples: own-speed error

- git: `acc92f7`
- run: 2026-11-23T09:43:44+00:00 · `python scripts/eval_samples.py --noise 3 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.53 | 0.5 % | 2.47 | ego frames measured 45/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.9 | 5.1 % | 2.96 | ego frames measured 42/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.48 | 2.4 % | 13.32 | ego frames measured 55/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.3 | 2.4 % | rear-end: 5.1 % (ego frames measured 42/69) |
| light=day | 3 | 1.3 | 2.4 % | rear-end: 5.1 % (ego frames measured 42/69) |
| surface=dry | 3 | 1.3 | 2.4 % | rear-end: 5.1 % (ego frames measured 42/69) |
| road=intersection_signal | 2 | 1.0 | 1.4 % | red-light: 2.4 % (ego frames measured 55/69) |
| road=multilane_road | 1 | 1.9 | 5.1 % | rear-end: 5.1 % (ego frames measured 42/69) |

## Verdicts

| Clip | Correct | Split |
|---|---|---|
| left-turn | True | {'A': 0.09090909090909093, 'B': 0.9090909090909091} |
| rear-end | True | {'A': 1.0, 'B': 0.0} |
| red-light | True | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 3.23 | 3.26 |
| 10-20 m | 51 | 2.73 | 3.18 |
| 20-40 m | 159 | 2.25 | 6.03 |
| 40-60 m | 49 | 10.22 | 14.33 |
