# Synthetic samples: own-speed error

- git: `bf861bc`
- run: 2026-11-29T05:39:30+00:00 · `python scripts/eval_samples.py --noise 3 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 4.77 | 10.5 % | 7.96 | ego frames measured 50/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 5.97 | 13.4 % | 12.01 | ego frames measured 41/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 4.03 | 10.5 % | 6.76 | ego frames measured 49/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 4.92 | 10.5 % | rear-end: 13.4 % (ego frames measured 41/69) |
| light=day | 3 | 4.92 | 10.5 % | rear-end: 13.4 % (ego frames measured 41/69) |
| surface=dry | 3 | 4.92 | 10.5 % | rear-end: 13.4 % (ego frames measured 41/69) |
| road=intersection_signal | 2 | 4.4 | 10.5 % | left-turn: 10.5 % (ego frames measured 50/69) |
| road=multilane_road | 1 | 5.97 | 13.4 % | rear-end: 13.4 % (ego frames measured 41/69) |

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
| 0-10 m | 8 | 4.6 | 4.9 |
| 10-20 m | 51 | 2.98 | 3.92 |
| 20-40 m | 159 | 3.6 | 3.88 |
| 40-60 m | 49 | 6.97 | 9.56 |
