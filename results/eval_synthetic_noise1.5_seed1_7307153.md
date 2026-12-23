# Synthetic samples: own-speed error

- git: `7307153`
- run: 2026-12-23T08:03:32+00:00 · `python scripts/eval_samples.py --noise 1.5`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| lane-change | light=day, surface=dry, road=multilane_road | 142 | 6.94 | 18.9 % | 14.46 | ego frames measured 24/69 |
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.26 | 5.5 % | 3.5 | ego frames measured 58/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 1.02 | 1.9 % | 2.89 | ego frames measured 57/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 1.27 | 3.6 % | 2.61 | ego frames measured 52/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 4 | 2.87 | 4.5 % | lane-change: 18.9 % (ego frames measured 24/69) |
| light=day | 4 | 2.87 | 4.5 % | lane-change: 18.9 % (ego frames measured 24/69) |
| surface=dry | 4 | 2.87 | 4.5 % | lane-change: 18.9 % (ego frames measured 24/69) |
| road=intersection_signal | 2 | 1.76 | 4.5 % | left-turn: 5.5 % (ego frames measured 58/69) |
| road=multilane_road | 2 | 3.98 | 10.4 % | lane-change: 18.9 % (ego frames measured 24/69) |

## Verdicts

**Wrong driver: 0/4** (must be 0) · correct 1 · abstained 3 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| lane-change | abstained | None |
| left-turn | abstained | None |
| rear-end | abstained | None |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 36 | 3.1 | 4.14 |
| 10-20 m | 98 | 2.44 | 3.26 |
| 20-40 m | 226 | 1.77 | 2.96 |
| 40-60 m | 49 | 5.92 | 7.23 |
