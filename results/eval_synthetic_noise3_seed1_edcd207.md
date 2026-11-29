# Synthetic samples: own-speed error

- git: `edcd207`
- run: 2026-11-29T05:43:20+00:00 · `python scripts/eval_samples.py --noise 3 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.88 | 7.0 % | 5.5 | ego frames measured 59/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.98 | 4.9 % | 4.05 | ego frames measured 55/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 2.41 | 6.8 % | 4.02 | ego frames measured 54/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 2.42 | 6.8 % | left-turn: 7.0 % (ego frames measured 59/69) |
| light=day | 3 | 2.42 | 6.8 % | left-turn: 7.0 % (ego frames measured 59/69) |
| surface=dry | 3 | 2.42 | 6.8 % | left-turn: 7.0 % (ego frames measured 59/69) |
| road=intersection_signal | 2 | 2.65 | 6.9 % | left-turn: 7.0 % (ego frames measured 59/69) |
| road=multilane_road | 1 | 1.98 | 4.9 % | rear-end: 4.9 % (ego frames measured 55/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.14666666666666667, 'B': 0.8533333333333333} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 2.01 | 2.05 |
| 10-20 m | 51 | 2.24 | 2.59 |
| 20-40 m | 159 | 2.81 | 4.15 |
| 40-60 m | 49 | 7.03 | 9.47 |
