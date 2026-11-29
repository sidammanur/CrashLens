# Synthetic samples: own-speed error

- git: `edcd207`
- run: 2026-11-29T05:43:49+00:00 · `python scripts/eval_samples.py --noise 3 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 4.49 | 10.5 % | 7.67 | ego frames measured 57/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 4.98 | 12.9 % | 6.52 | ego frames measured 54/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 3.98 | 10.5 % | 5.74 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 4.48 | 10.5 % | rear-end: 12.9 % (ego frames measured 54/69) |
| light=day | 3 | 4.48 | 10.5 % | rear-end: 12.9 % (ego frames measured 54/69) |
| surface=dry | 3 | 4.48 | 10.5 % | rear-end: 12.9 % (ego frames measured 54/69) |
| road=intersection_signal | 2 | 4.24 | 10.5 % | left-turn: 10.5 % (ego frames measured 57/69) |
| road=multilane_road | 1 | 4.98 | 12.9 % | rear-end: 12.9 % (ego frames measured 54/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.18744650499286736, 'B': 0.8125534950071327} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 4.57 | 4.92 |
| 10-20 m | 51 | 3.17 | 3.89 |
| 20-40 m | 159 | 3.7 | 4.01 |
| 40-60 m | 49 | 7.31 | 9.51 |
