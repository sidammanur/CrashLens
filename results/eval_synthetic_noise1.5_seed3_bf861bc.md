# Synthetic samples: own-speed error

- git: `bf861bc`
- run: 2026-11-29T05:38:34+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 0.28 | 0.7 % | 0.64 | ego frames measured 53/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.03 | 1.1 % | 7.44 | ego frames measured 50/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.35 | 0.5 % | 1.42 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 0.55 | 0.7 % | rear-end: 1.1 % (ego frames measured 50/69) |
| light=day | 3 | 0.55 | 0.7 % | rear-end: 1.1 % (ego frames measured 50/69) |
| surface=dry | 3 | 0.55 | 0.7 % | rear-end: 1.1 % (ego frames measured 50/69) |
| road=intersection_signal | 2 | 0.32 | 0.6 % | left-turn: 0.7 % (ego frames measured 53/69) |
| road=multilane_road | 1 | 1.03 | 1.1 % | rear-end: 1.1 % (ego frames measured 50/69) |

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
| 0-10 m | 8 | 1.09 | 1.17 |
| 10-20 m | 51 | 0.68 | 1.81 |
| 20-40 m | 159 | 0.79 | 3.36 |
| 40-60 m | 49 | 6.86 | 9.96 |
