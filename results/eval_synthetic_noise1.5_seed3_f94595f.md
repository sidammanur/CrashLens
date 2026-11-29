# Synthetic samples: own-speed error

- git: `f94595f`
- run: 2026-11-29T00:23:04+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.76 | 1.1 % | 5.26 | ego frames measured 47/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.78 | 0.5 % | 13.84 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.35 | 2.2 % | 9.26 | ego frames measured 48/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.3 | 1.1 % | red-light: 2.2 % (ego frames measured 48/69) |
| light=day | 3 | 1.3 | 1.1 % | red-light: 2.2 % (ego frames measured 48/69) |
| surface=dry | 3 | 1.3 | 1.1 % | red-light: 2.2 % (ego frames measured 48/69) |
| road=intersection_signal | 2 | 1.06 | 1.7 % | red-light: 2.2 % (ego frames measured 48/69) |
| road=multilane_road | 1 | 1.78 | 0.5 % | rear-end: 0.5 % (ego frames measured 43/69) |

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
| 0-10 m | 8 | 1.13 | 1.32 |
| 10-20 m | 51 | 0.69 | 1.89 |
| 20-40 m | 159 | 0.78 | 3.49 |
| 40-60 m | 49 | 7.08 | 10.22 |
