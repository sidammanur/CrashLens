# Synthetic samples: own-speed error

- git: `589ec4a`
- run: 2026-11-23T09:23:33+00:00 · `python scripts/eval_samples.py --noise 1.5`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.14 | 2.5 % | 4.21 | ego frames measured 48/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.34 | 3.3 % | 3.13 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.05 | 1.2 % | 9.01 | ego frames measured 48/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.18 | 2.5 % | rear-end: 3.3 % (ego frames measured 43/69) |
| light=day | 3 | 1.18 | 2.5 % | rear-end: 3.3 % (ego frames measured 43/69) |
| surface=dry | 3 | 1.18 | 2.5 % | rear-end: 3.3 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 1.09 | 1.9 % | left-turn: 2.5 % (ego frames measured 48/69) |
| road=multilane_road | 1 | 1.34 | 3.3 % | rear-end: 3.3 % (ego frames measured 43/69) |

## Verdicts

| Clip | Correct | Split |
|---|---|---|
| left-turn | True | {'A': 0.06705539358600582, 'B': 0.9329446064139941} |
| rear-end | True | {'A': 1.0, 'B': 0.0} |
| red-light | True | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.22 | 1.44 |
| 10-20 m | 51 | 1.19 | 2.27 |
| 20-40 m | 159 | 1.33 | 3.37 |
| 40-60 m | 49 | 5.23 | 6.79 |
