# Synthetic samples: own-speed error

- git: `d0f7b0b`
- run: 2026-12-10T23:59:25+00:00 · `python scripts/eval_samples.py --noise 3 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.47 | 5.6 % | 5.54 | ego frames measured 60/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.81 | 3.8 % | 4.03 | ego frames measured 54/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 2.15 | 5.9 % | 4.29 | ego frames measured 51/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 2.14 | 5.6 % | red-light: 5.9 % (ego frames measured 51/69) |
| light=day | 3 | 2.14 | 5.6 % | red-light: 5.9 % (ego frames measured 51/69) |
| surface=dry | 3 | 2.14 | 5.6 % | red-light: 5.9 % (ego frames measured 51/69) |
| road=intersection_signal | 2 | 2.31 | 5.8 % | red-light: 5.9 % (ego frames measured 51/69) |
| road=multilane_road | 1 | 1.81 | 3.8 % | rear-end: 3.8 % (ego frames measured 54/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.12931825129929686, 'B': 0.8706817487007031} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 2.13 | 2.18 |
| 10-20 m | 51 | 2.38 | 2.73 |
| 20-40 m | 159 | 2.9 | 4.3 |
| 40-60 m | 49 | 7.08 | 8.16 |
