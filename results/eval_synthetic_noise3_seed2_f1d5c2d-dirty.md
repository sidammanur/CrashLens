# Synthetic samples: own-speed error

- git: `f1d5c2d` (dirty tree)
- run: 2026-11-29T05:49:42+00:00 · `python scripts/eval_samples.py --noise 3 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 4.73 | 10.2 % | 9.08 | ego frames measured 56/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 4.31 | 10.0 % | 6.95 | ego frames measured 54/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 3.82 | 9.9 % | 6.22 | ego frames measured 51/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 4.29 | 10.0 % | left-turn: 10.2 % (ego frames measured 56/69) |
| light=day | 3 | 4.29 | 10.0 % | left-turn: 10.2 % (ego frames measured 56/69) |
| surface=dry | 3 | 4.29 | 10.0 % | left-turn: 10.2 % (ego frames measured 56/69) |
| road=intersection_signal | 2 | 4.28 | 10.1 % | left-turn: 10.2 % (ego frames measured 56/69) |
| road=multilane_road | 1 | 4.31 | 10.0 % | rear-end: 10.0 % (ego frames measured 54/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.20179372197309417, 'B': 0.7982062780269058} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.09274193548387095, 'B': 0.907258064516129} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 4.57 | 4.93 |
| 10-20 m | 51 | 3.18 | 3.89 |
| 20-40 m | 159 | 3.72 | 4.0 |
| 40-60 m | 49 | 7.62 | 9.76 |
