# Synthetic samples: own-speed error

- git: `bf861bc`
- run: 2026-11-29T05:37:39+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.75 | 4.4 % | 2.58 | ego frames measured 51/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.47 | 2.5 % | 9.1 | ego frames measured 50/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.52 | 4.3 % | 3.45 | ego frames measured 51/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.58 | 4.3 % | left-turn: 4.4 % (ego frames measured 51/69) |
| light=day | 3 | 1.58 | 4.3 % | left-turn: 4.4 % (ego frames measured 51/69) |
| surface=dry | 3 | 1.58 | 4.3 % | left-turn: 4.4 % (ego frames measured 51/69) |
| road=intersection_signal | 2 | 1.64 | 4.3 % | left-turn: 4.4 % (ego frames measured 51/69) |
| road=multilane_road | 1 | 1.47 | 2.5 % | rear-end: 2.5 % (ego frames measured 50/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.11111111111111112, 'B': 0.8888888888888888} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.14 | 1.27 |
| 10-20 m | 51 | 1.16 | 2.05 |
| 20-40 m | 159 | 1.35 | 3.25 |
| 40-60 m | 49 | 5.87 | 8.12 |
