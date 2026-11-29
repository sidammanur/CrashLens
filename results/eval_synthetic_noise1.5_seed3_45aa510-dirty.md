# Synthetic samples: own-speed error

- git: `45aa510` (dirty tree)
- run: 2026-11-29T19:20:26+00:00 · `python scripts/eval_samples.py red-light --noise 1.5 --seed 3 --keep /private/tmp/claude-501/-Users-agsiddharth-PycharmProjects-CrashLens/0ea97987-649c-4b19-85ae-3c129a8dad79/scratchpad/rl15`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.43 | 1.0 % | 1.31 | ego frames measured 54/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 1 | 0.43 | 1.0 % | red-light: 1.0 % (ego frames measured 54/69) |
| light=day | 1 | 0.43 | 1.0 % | red-light: 1.0 % (ego frames measured 54/69) |
| surface=dry | 1 | 0.43 | 1.0 % | red-light: 1.0 % (ego frames measured 54/69) |
| road=intersection_signal | 1 | 0.43 | 1.0 % | red-light: 1.0 % (ego frames measured 54/69) |

## Verdicts

**Wrong driver: 0/1** (must be 0) · correct 1 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| red-light | correct | {'A': 0.0, 'B': 1.0} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 1 | 1.41 | 1.41 |
| 10-20 m | 14 | 1.81 | 2.15 |
| 20-40 m | 26 | 3.73 | 5.69 |
| 40-60 m | 26 | 5.46 | 7.81 |
