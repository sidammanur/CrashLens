# Synthetic samples: own-speed error

- git: `bf861bc`
- run: 2026-11-29T05:39:01+00:00 · `python scripts/eval_samples.py --noise 3 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.78 | 7.1 % | 4.08 | ego frames measured 51/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.38 | 4.9 % | 10.46 | ego frames measured 48/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 2.45 | 6.8 % | 4.97 | ego frames measured 51/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 2.54 | 6.8 % | left-turn: 7.1 % (ego frames measured 51/69) |
| light=day | 3 | 2.54 | 6.8 % | left-turn: 7.1 % (ego frames measured 51/69) |
| surface=dry | 3 | 2.54 | 6.8 % | left-turn: 7.1 % (ego frames measured 51/69) |
| road=intersection_signal | 2 | 2.62 | 6.9 % | left-turn: 7.1 % (ego frames measured 51/69) |
| road=multilane_road | 1 | 2.38 | 4.9 % | rear-end: 4.9 % (ego frames measured 48/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.13978494623655913, 'B': 0.8602150537634409} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.91 | 1.96 |
| 10-20 m | 51 | 2.19 | 2.57 |
| 20-40 m | 159 | 2.81 | 4.12 |
| 40-60 m | 49 | 7.1 | 9.62 |
