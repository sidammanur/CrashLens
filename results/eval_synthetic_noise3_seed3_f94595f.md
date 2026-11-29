# Synthetic samples: own-speed error

- git: `f94595f`
- run: 2026-11-29T00:27:14+00:00 · `python scripts/eval_samples.py --noise 3 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.71 | 0.5 % | 4.65 | ego frames measured 47/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.11 | 5.1 % | 5.47 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.27 | 2.3 % | 8.14 | ego frames measured 48/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.36 | 2.3 % | rear-end: 5.1 % (ego frames measured 43/69) |
| light=day | 3 | 1.36 | 2.3 % | rear-end: 5.1 % (ego frames measured 43/69) |
| surface=dry | 3 | 1.36 | 2.3 % | rear-end: 5.1 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 0.99 | 1.4 % | red-light: 2.3 % (ego frames measured 48/69) |
| road=multilane_road | 1 | 2.11 | 5.1 % | rear-end: 5.1 % (ego frames measured 43/69) |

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
| 0-10 m | 8 | 3.23 | 3.28 |
| 10-20 m | 51 | 2.66 | 3.14 |
| 20-40 m | 159 | 2.44 | 6.49 |
| 40-60 m | 49 | 13.99 | 20.69 |
