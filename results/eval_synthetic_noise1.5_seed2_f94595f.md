# Synthetic samples: own-speed error

- git: `f94595f`
- run: 2026-11-29T00:19:06+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.16 | 5.5 % | 3.1 | ego frames measured 48/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.77 | 6.8 % | 3.64 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.96 | 4.8 % | 9.58 | ego frames measured 47/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 2.3 | 5.5 % | rear-end: 6.8 % (ego frames measured 43/69) |
| light=day | 3 | 2.3 | 5.5 % | rear-end: 6.8 % (ego frames measured 43/69) |
| surface=dry | 3 | 2.3 | 5.5 % | rear-end: 6.8 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 2.06 | 5.2 % | left-turn: 5.5 % (ego frames measured 48/69) |
| road=multilane_road | 1 | 2.77 | 6.8 % | rear-end: 6.8 % (ego frames measured 43/69) |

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
| 0-10 m | 8 | 1.42 | 1.47 |
| 10-20 m | 51 | 1.46 | 2.02 |
| 20-40 m | 159 | 2.26 | 2.7 |
| 40-60 m | 49 | 2.25 | 2.87 |
