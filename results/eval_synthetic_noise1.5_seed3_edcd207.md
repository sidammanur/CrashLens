# Synthetic samples: own-speed error

- git: `edcd207`
- run: 2026-11-29T05:42:50+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.34 | 0.8 % | 1.44 | ego frames measured 61/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 0.72 | 1.1 % | 2.84 | ego frames measured 58/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.32 | 0.5 % | 0.82 | ego frames measured 55/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 0.46 | 0.8 % | rear-end: 1.1 % (ego frames measured 58/69) |
| light=day | 3 | 0.46 | 0.8 % | rear-end: 1.1 % (ego frames measured 58/69) |
| surface=dry | 3 | 0.46 | 0.8 % | rear-end: 1.1 % (ego frames measured 58/69) |
| road=intersection_signal | 2 | 0.33 | 0.7 % | left-turn: 0.8 % (ego frames measured 61/69) |
| road=multilane_road | 1 | 0.72 | 1.1 % | rear-end: 1.1 % (ego frames measured 58/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.07514450867052022, 'B': 0.9248554913294798} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.11 | 1.21 |
| 10-20 m | 51 | 0.7 | 1.9 |
| 20-40 m | 159 | 0.67 | 3.28 |
| 40-60 m | 49 | 6.81 | 9.82 |
