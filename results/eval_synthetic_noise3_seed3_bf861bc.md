# Synthetic samples: own-speed error

- git: `bf861bc`
- run: 2026-11-29T05:39:57+00:00 · `python scripts/eval_samples.py --noise 3 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.69 | 1.4 % | 1.67 | ego frames measured 52/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.0 | 3.8 % | 9.73 | ego frames measured 48/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.56 | 1.8 % | 2.12 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.08 | 1.8 % | rear-end: 3.8 % (ego frames measured 48/69) |
| light=day | 3 | 1.08 | 1.8 % | rear-end: 3.8 % (ego frames measured 48/69) |
| surface=dry | 3 | 1.08 | 1.8 % | rear-end: 3.8 % (ego frames measured 48/69) |
| road=intersection_signal | 2 | 0.62 | 1.6 % | red-light: 1.8 % (ego frames measured 53/69) |
| road=multilane_road | 1 | 2.0 | 3.8 % | rear-end: 3.8 % (ego frames measured 48/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.09090909090909091, 'B': 0.9090909090909091} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 3.2 | 3.24 |
| 10-20 m | 51 | 2.65 | 3.12 |
| 20-40 m | 159 | 2.44 | 6.34 |
| 40-60 m | 49 | 13.68 | 20.24 |
