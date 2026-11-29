# Synthetic samples: own-speed error

- git: `fe83292` (dirty tree)
- run: 2026-11-29T19:26:00+00:00 · `python scripts/eval_samples.py red-light --noise 3 --seed 2 --keep /private/tmp/claude-501/-Users-agsiddharth-PycharmProjects-CrashLens/0ea97987-649c-4b19-85ae-3c129a8dad79/scratchpad/rlf2`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| red-light | light=day, surface=dry, road=intersection_signal | 142 | 3.82 | 9.9 % | 6.22 | ego frames measured 51/69 |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 1 | 3.82 | 9.9 % | red-light: 9.9 % (ego frames measured 51/69) |
| light=day | 1 | 3.82 | 9.9 % | red-light: 9.9 % (ego frames measured 51/69) |
| surface=dry | 1 | 3.82 | 9.9 % | red-light: 9.9 % (ego frames measured 51/69) |
| road=intersection_signal | 1 | 3.82 | 9.9 % | red-light: 9.9 % (ego frames measured 51/69) |

## Verdicts

**Wrong driver: 0/1** (must be 0) · correct 1 · abstained 0 · right driver, wrong rule 0

| Clip | Outcome | Split |
|---|---|---|
| red-light | correct | {'A': 0.09274193548387095, 'B': 0.907258064516129} |

## Other-vehicle position error vs distance

| Distance | Samples | Median (m) | p90 (m) |
|---|---|---|---|
| 0-10 m | 1 | 1.06 | 1.06 |
| 10-20 m | 14 | 1.44 | 1.82 |
| 20-40 m | 26 | 3.88 | 5.63 |
| 40-60 m | 26 | 8.06 | 9.47 |
