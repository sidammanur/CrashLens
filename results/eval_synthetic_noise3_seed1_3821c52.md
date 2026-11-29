# Synthetic samples: own-speed error

- git: `3821c52`
- run: 2026-11-29T05:33:21+00:00 · `python scripts/eval_samples.py --noise 3 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.92 | 4.8 % | 2.94 | ego frames measured 59/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.24 | 3.8 % | 10.47 | ego frames measured 47/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.11 | 1.8 % | 3.58 | ego frames measured 51/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.76 | 3.8 % | left-turn: 4.8 % (ego frames measured 59/69) |
| light=day | 3 | 1.76 | 3.8 % | left-turn: 4.8 % (ego frames measured 59/69) |
| surface=dry | 3 | 1.76 | 3.8 % | left-turn: 4.8 % (ego frames measured 59/69) |
| road=intersection_signal | 2 | 1.52 | 3.3 % | left-turn: 4.8 % (ego frames measured 59/69) |
| road=multilane_road | 1 | 2.24 | 3.8 % | rear-end: 3.8 % (ego frames measured 47/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.10364145658263306, 'B': 0.896358543417367} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.92 | 1.96 |
| 10-20 m | 51 | 2.22 | 2.65 |
| 20-40 m | 159 | 2.77 | 4.39 |
| 40-60 m | 49 | 7.45 | 9.64 |
