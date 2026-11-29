# Synthetic samples: own-speed error

- git: `f1d5c2d` (dirty tree)
- run: 2026-11-29T05:48:04+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.17 | 5.9 % | 3.18 | ego frames measured 60/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.71 | 6.2 % | 5.46 | ego frames measured 57/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 2.61 | 6.3 % | 4.77 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 2.5 | 6.2 % | red-light: 6.3 % (ego frames measured 52/69) |
| light=day | 3 | 2.5 | 6.2 % | red-light: 6.3 % (ego frames measured 52/69) |
| surface=dry | 3 | 2.5 | 6.2 % | red-light: 6.3 % (ego frames measured 52/69) |
| road=intersection_signal | 2 | 2.39 | 6.1 % | red-light: 6.3 % (ego frames measured 52/69) |
| road=multilane_road | 1 | 2.71 | 6.2 % | rear-end: 6.2 % (ego frames measured 57/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.10614525139664804, 'B': 0.8938547486033519} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.49 | 1.53 |
| 10-20 m | 51 | 1.54 | 1.75 |
| 20-40 m | 159 | 2.35 | 2.72 |
| 40-60 m | 49 | 1.67 | 2.04 |
