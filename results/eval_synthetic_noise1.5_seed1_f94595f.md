# Synthetic samples: own-speed error

- git: `f94595f`
- run: 2026-11-29T00:18:42+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.13 | 2.5 % | 4.06 | ego frames measured 48/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.3 | 3.2 % | 2.97 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.05 | 1.2 % | 8.99 | ego frames measured 48/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.16 | 2.5 % | rear-end: 3.2 % (ego frames measured 43/69) |
| light=day | 3 | 1.16 | 2.5 % | rear-end: 3.2 % (ego frames measured 43/69) |
| surface=dry | 3 | 1.16 | 2.5 % | rear-end: 3.2 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 1.09 | 1.9 % | left-turn: 2.5 % (ego frames measured 48/69) |
| road=multilane_road | 1 | 1.3 | 3.2 % | rear-end: 3.2 % (ego frames measured 43/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.06976744186046512, 'B': 0.9302325581395349} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.21 | 1.41 |
| 10-20 m | 51 | 1.17 | 2.14 |
| 20-40 m | 159 | 1.35 | 3.51 |
| 40-60 m | 49 | 6.23 | 8.41 |
