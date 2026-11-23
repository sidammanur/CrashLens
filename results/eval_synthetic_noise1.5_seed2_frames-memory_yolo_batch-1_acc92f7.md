# Synthetic samples: own-speed error

- git: `acc92f7`
- run: 2026-11-23T09:42:23+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.19 | 5.5 % | 3.19 | ego frames measured 48/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.82 | 7.0 % | 4.41 | ego frames measured 43/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.96 | 4.8 % | 9.53 | ego frames measured 47/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 2.32 | 5.5 % | rear-end: 7.0 % (ego frames measured 43/69) |
| light=day | 3 | 2.32 | 5.5 % | rear-end: 7.0 % (ego frames measured 43/69) |
| surface=dry | 3 | 2.32 | 5.5 % | rear-end: 7.0 % (ego frames measured 43/69) |
| road=intersection_signal | 2 | 2.08 | 5.2 % | left-turn: 5.5 % (ego frames measured 48/69) |
| road=multilane_road | 1 | 2.82 | 7.0 % | rear-end: 7.0 % (ego frames measured 43/69) |

## Verdicts

| Clip | Correct | Split |
|---|---|---|
| left-turn | True | {'A': 0.11357340720221605, 'B': 0.8864265927977839} |
| rear-end | True | {'A': 1.0, 'B': 0.0} |
| red-light | True | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.36 | 1.39 |
| 10-20 m | 51 | 1.36 | 1.88 |
| 20-40 m | 159 | 2.24 | 2.75 |
| 40-60 m | 49 | 2.29 | 3.98 |
