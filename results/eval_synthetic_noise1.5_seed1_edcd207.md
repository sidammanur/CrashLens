# Synthetic samples: own-speed error

- git: `edcd207`
- run: 2026-11-29T05:41:50+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 1`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 1.78 | 4.4 % | 2.6 | ego frames measured 60/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.01 | 2.4 % | 2.78 | ego frames measured 58/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.53 | 4.3 % | 2.9 | ego frames measured 54/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 1.44 | 4.3 % | left-turn: 4.4 % (ego frames measured 60/69) |
| light=day | 3 | 1.44 | 4.3 % | left-turn: 4.4 % (ego frames measured 60/69) |
| surface=dry | 3 | 1.44 | 4.3 % | left-turn: 4.4 % (ego frames measured 60/69) |
| road=intersection_signal | 2 | 1.66 | 4.3 % | left-turn: 4.4 % (ego frames measured 60/69) |
| road=multilane_road | 1 | 1.01 | 2.4 % | rear-end: 2.4 % (ego frames measured 58/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.11357340720221605, 'B': 0.8864265927977839} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.13 | 1.26 |
| 10-20 m | 51 | 1.16 | 2.07 |
| 20-40 m | 159 | 1.37 | 3.27 |
| 40-60 m | 49 | 5.83 | 7.95 |
