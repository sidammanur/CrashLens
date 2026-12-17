# Synthetic samples: own-speed error

- git: `1c85db0`
- run: 2026-12-13T07:05:36+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.26 | 5.5 % | 3.5 | ego frames measured 58/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.02 | 1.9 % | 2.89 | ego frames measured 57/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.27 | 3.6 % | 2.61 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.52 | 3.6 % | left-turn: 5.5 % (ego frames measured 58/69) |
| light=day | 3 | 1.52 | 3.6 % | left-turn: 5.5 % (ego frames measured 58/69) |
| surface=dry | 3 | 1.52 | 3.6 % | left-turn: 5.5 % (ego frames measured 58/69) |
| road=intersection_signal | 2 | 1.76 | 4.5 % | left-turn: 5.5 % (ego frames measured 58/69) |
| road=multilane_road | 1 | 1.02 | 1.9 % | rear-end: 1.9 % (ego frames measured 57/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 1 · abstained 2 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | abstained | None |
| rear-end | abstained | None |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.28 | 1.41 |
| 10-20 m | 51 | 1.32 | 2.2 |
| 20-40 m | 159 | 1.49 | 3.4 |
| 40-60 m | 49 | 5.92 | 7.23 |
