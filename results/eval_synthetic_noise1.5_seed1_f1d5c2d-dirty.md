# Synthetic samples: own-speed error

- git: `f1d5c2d` (dirty tree)
- run: 2026-11-29T05:47:33+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.43 | 3.3 % | 2.66 | ego frames measured 60/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.02 | 1.9 % | 2.89 | ego frames measured 57/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.27 | 3.4 % | 3.11 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.24 | 3.3 % | red-light: 3.4 % (ego frames measured 52/69) |
| light=day | 3 | 1.24 | 3.3 % | red-light: 3.4 % (ego frames measured 52/69) |
| surface=dry | 3 | 1.24 | 3.3 % | red-light: 3.4 % (ego frames measured 52/69) |
| road=intersection_signal | 2 | 1.35 | 3.3 % | red-light: 3.4 % (ego frames measured 52/69) |
| road=multilane_road | 1 | 1.02 | 1.9 % | rear-end: 1.9 % (ego frames measured 57/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.09604519774011301, 'B': 0.903954802259887} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.13 | 1.26 |
| 10-20 m | 51 | 1.17 | 2.07 |
| 20-40 m | 159 | 1.34 | 3.27 |
| 40-60 m | 49 | 5.77 | 7.73 |
