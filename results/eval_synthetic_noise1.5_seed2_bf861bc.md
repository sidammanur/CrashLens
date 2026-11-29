# Synthetic samples: own-speed error

- git: `bf861bc`
- run: 2026-11-29T05:38:06+00:00 · `python scripts/eval_samples.py --noise 1.5 --seed 2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| left-turn | light=day, surface=dry, road=intersection_signal | 142 | 2.46 | 6.2 % | 2.95 | ego frames measured 51/69 |
| rear-end | light=day, surface=dry, road=multilane_road | 142 | 2.69 | 5.8 % | 10.16 | ego frames measured 49/69 |
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 2.21 | 5.9 % | 3.29 | ego frames measured 50/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 3 | 2.45 | 5.9 % | left-turn: 6.2 % (ego frames measured 51/69) |
| light=day | 3 | 2.45 | 5.9 % | left-turn: 6.2 % (ego frames measured 51/69) |
| surface=dry | 3 | 2.45 | 5.9 % | left-turn: 6.2 % (ego frames measured 51/69) |
| road=intersection_signal | 2 | 2.33 | 6.1 % | left-turn: 6.2 % (ego frames measured 51/69) |
| road=multilane_road | 1 | 2.69 | 5.8 % | rear-end: 5.8 % (ego frames measured 49/69) |

## Verdicts

**Wrong driver: 0/3** (must be 0) · correct 3 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| left-turn | correct | {'A': 0.12806539509536782, 'B': 0.8719346049046321} |
| rear-end | correct | {'A': 1.0, 'B': 0.0} |
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 8 | 1.4 | 1.45 |
| 10-20 m | 51 | 1.48 | 1.97 |
| 20-40 m | 159 | 2.27 | 2.74 |
| 40-60 m | 49 | 1.95 | 2.4 |
