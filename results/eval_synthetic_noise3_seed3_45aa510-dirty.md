# Synthetic samples: own-speed error

- git: `45aa510` (dirty tree)
- run: 2026-11-29T19:19:53+00:00 · `python scripts/eval_samples.py red-light --noise 3 --seed 3 --keep /private/tmp/claude-501/-Users-agsiddharth-PycharmProjects-CrashLens/0ea97987-649c-4b19-85ae-3c129a8dad79/scratchpad/rl3`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 0.54 | 1.3 % | 1.54 | ego frames measured 53/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 1 | 0.54 | 1.3 % | red-light: 1.3 % (ego frames measured 53/69) |
| light=day | 1 | 0.54 | 1.3 % | red-light: 1.3 % (ego frames measured 53/69) |
| surface=dry | 1 | 0.54 | 1.3 % | red-light: 1.3 % (ego frames measured 53/69) |
| road=intersection_signal | 1 | 0.54 | 1.3 % | red-light: 1.3 % (ego frames measured 53/69) |

## Verdicts

**Wrong driver: 0/1** (must be 0) · correct 0 · abstained 1 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| red-light | abstained | None |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 1 | 1.76 | 1.76 |
| 10-20 m | 14 | 2.67 | 3.53 |
| 20-40 m | 26 | 7.42 | 11.51 |
| 40-60 m | 26 | 10.84 | 13.18 |
