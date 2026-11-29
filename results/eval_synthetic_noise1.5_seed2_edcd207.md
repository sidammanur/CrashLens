# Synthetic samples: own-speed error

- git: `edcd207`
- run: 2026-11-29T05:42:19+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.44 | 6.2 % | 2.94 | ego frames measured 60/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.15 | 5.6 % | 2.93 | ego frames measured 57/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 2.33 | 6.3 % | 3.71 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 2.31 | 6.2 % | red-light: 6.3 % (ego frames measured 53/69) |
| light=day | 3 | 2.31 | 6.2 % | red-light: 6.3 % (ego frames measured 53/69) |
| surface=dry | 3 | 2.31 | 6.2 % | red-light: 6.3 % (ego frames measured 53/69) |
| road=intersection_signal | 2 | 2.38 | 6.2 % | red-light: 6.3 % (ego frames measured 53/69) |
| road=multilane_road | 1 | 2.15 | 5.6 % | rear-end: 5.6 % (ego frames measured 57/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.1256830601092896, 'B': 0.8743169398907105} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.49 | 1.52 |
| 10-20 m | 51 | 1.54 | 1.82 |
| 20-40 m | 159 | 2.3 | 2.73 |
| 40-60 m | 49 | 1.73 | 2.27 |
