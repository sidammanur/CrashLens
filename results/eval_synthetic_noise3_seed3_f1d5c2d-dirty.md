# Synthetic samples: own-speed error

- git: `f1d5c2d` (dirty tree)
- run: 2026-11-29T05:50:15+00:00 · `python scripts/eval_samples.py --noise 3 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.71 | 1.1 % | 1.85 | ego frames measured 61/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.72 | 4.0 % | 3.94 | ego frames measured 52/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.54 | 1.3 % | 1.54 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 0.99 | 1.3 % | rear-end: 4.0 % (ego frames measured 52/69) |
| light=day | 3 | 0.99 | 1.3 % | rear-end: 4.0 % (ego frames measured 52/69) |
| surface=dry | 3 | 0.99 | 1.3 % | rear-end: 4.0 % (ego frames measured 52/69) |
| road=intersection_signal | 2 | 0.62 | 1.2 % | red-light: 1.3 % (ego frames measured 53/69) |
| road=multilane_road | 1 | 1.72 | 4.0 % | rear-end: 4.0 % (ego frames measured 52/69) |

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
| 0-10 m | 8 | 3.05 | 3.12 |
| 10-20 m | 51 | 2.65 | 2.98 |
| 20-40 m | 159 | 2.49 | 6.34 |
| 40-60 m | 49 | 13.75 | 20.41 |
