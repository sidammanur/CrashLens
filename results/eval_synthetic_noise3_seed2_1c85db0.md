# Synthetic samples: own-speed error

- git: `1c85db0`
- run: 2026-12-13T07:12:10+00:00 · `python scripts/eval_samples.py --noise 3 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 4.97 | 10.5 % | 9.53 | ego frames measured 55/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 5.75 | 14.8 % | 7.88 | ego frames measured 54/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 3.98 | 10.8 % | 6.6 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 4.9 | 10.8 % | rear-end: 14.8 % (ego frames measured 54/69) |
| light=day | 3 | 4.9 | 10.8 % | rear-end: 14.8 % (ego frames measured 54/69) |
| surface=dry | 3 | 4.9 | 10.8 % | rear-end: 14.8 % (ego frames measured 54/69) |
| road=intersection_signal | 2 | 4.47 | 10.7 % | red-light: 10.8 % (ego frames measured 52/69) |
| road=multilane_road | 1 | 5.75 | 14.8 % | rear-end: 14.8 % (ego frames measured 54/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 2 · abstained 1 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.0, 'B': 1.0} |
| rear-end | abstained | None |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 5.81 | 6.14 |
| 10-20 m | 51 | 3.67 | 5.05 |
| 20-40 m | 159 | 4.55 | 5.54 |
| 40-60 m | 49 | 10.15 | 12.13 |
