# Synthetic samples: own-speed error

- git: `3821c52`
- run: 2026-11-29T05:32:05+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.12 | 2.7 % | 2.08 | ego frames measured 58/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.49 | 2.0 % | 9.1 | ego frames measured 49/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.93 | 1.7 % | 5.62 | ego frames measured 51/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.18 | 2.0 % | left-turn: 2.7 % (ego frames measured 58/69) |
| light=day | 3 | 1.18 | 2.0 % | left-turn: 2.7 % (ego frames measured 58/69) |
| surface=dry | 3 | 1.18 | 2.0 % | left-turn: 2.7 % (ego frames measured 58/69) |
| road=intersection_signal | 2 | 1.03 | 2.2 % | left-turn: 2.7 % (ego frames measured 58/69) |
| road=multilane_road | 1 | 1.49 | 2.0 % | rear-end: 2.0 % (ego frames measured 49/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.08831908831908832, 'B': 0.9116809116809117} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.14 | 1.34 |
| 10-20 m | 51 | 1.17 | 2.13 |
| 20-40 m | 159 | 1.33 | 3.48 |
| 40-60 m | 49 | 6.2 | 8.39 |
