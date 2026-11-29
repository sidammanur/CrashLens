# Synthetic samples: own-speed error

- git: `3821c52`
- run: 2026-11-29T05:32:56+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.52 | 1.3 % | 1.05 | ego frames measured 59/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.24 | 1.4 % | 7.44 | ego frames measured 49/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.19 | 2.2 % | 7.43 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 0.98 | 1.4 % | red-light: 2.2 % (ego frames measured 53/69) |
| light=day | 3 | 0.98 | 1.4 % | red-light: 2.2 % (ego frames measured 53/69) |
| surface=dry | 3 | 0.98 | 1.4 % | red-light: 2.2 % (ego frames measured 53/69) |
| road=intersection_signal | 2 | 0.85 | 1.8 % | red-light: 2.2 % (ego frames measured 53/69) |
| road=multilane_road | 1 | 1.24 | 1.4 % | rear-end: 1.4 % (ego frames measured 49/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.0, 'B': 1.0} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.09 | 1.22 |
| 10-20 m | 51 | 0.68 | 1.88 |
| 20-40 m | 159 | 0.8 | 3.47 |
| 40-60 m | 49 | 7.08 | 10.25 |
