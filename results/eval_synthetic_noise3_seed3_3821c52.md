# Synthetic samples: own-speed error

- git: `3821c52`
- run: 2026-11-29T05:34:11+00:00 · `python scripts/eval_samples.py --noise 3 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.45 | 0.5 % | 1.4 | ego frames measured 58/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.2 | 4.2 % | 9.74 | ego frames measured 48/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.11 | 2.0 % | 6.62 | ego frames measured 55/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.25 | 2.0 % | rear-end: 4.2 % (ego frames measured 48/69) |
| light=day | 3 | 1.25 | 2.0 % | rear-end: 4.2 % (ego frames measured 48/69) |
| surface=dry | 3 | 1.25 | 2.0 % | rear-end: 4.2 % (ego frames measured 48/69) |
| road=intersection_signal | 2 | 0.78 | 1.2 % | red-light: 2.0 % (ego frames measured 55/69) |
| road=multilane_road | 1 | 2.2 | 4.2 % | rear-end: 4.2 % (ego frames measured 48/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.08571428571428573, 'B': 0.9142857142857143} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 3.2 | 3.24 |
| 10-20 m | 51 | 2.65 | 3.12 |
| 20-40 m | 159 | 2.44 | 6.47 |
| 40-60 m | 49 | 13.98 | 20.67 |
