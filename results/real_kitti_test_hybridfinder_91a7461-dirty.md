# Real-world measurement accuracy: kitti_test_hybridfinder

Commit `91a7461` (dirty) · 2026-12-11T20:03:56+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti --split test --variants clean --finder hybrid` · 229 s

Sequences (11): 0006, 0007, 0008, 0010, 0012, 0013, 0014, 0015, 0016, 0018, 0019

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 11 | 0.90 | 12.9 | 2.83 | 0.812 (n=4017) | 0.792 |
| clean/realistic | 9 | 2.15 | 29.5 | 3.17 | 0.439 (n=3530) | 0.695 |
| clean/realistic_lowconf | 1 | 1.10 | 11.1 | 10.57 | 0.500 (n=18) | 0.582 |

### Position error, clean/oracle (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 418 | 1.87 | 1.32 | 4.28 | 1.86 | 15.6 | 1.11 | 0.83 | 2.10 |
| 10-20 m | 1316 | 1.83 | 1.53 | 3.96 | 1.66 | 10.4 | 0.57 | 0.47 | 1.21 |
| 20-40 m | 3449 | 7.54 | 4.70 | 17.39 | 6.08 | 15.9 | 1.47 | 0.46 | 4.03 |
| 40+ m | 1855 | 12.38 | 9.53 | 27.24 | 0.01 | 18.6 | 1.73 | 0.87 | 4.36 |

### Position error, clean/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 414 | 2.01 | 1.57 | 4.44 | 0.12 | 19.0 | 2.02 | 1.26 | 4.57 |
| 10-20 m | 1280 | 4.52 | 3.82 | 7.89 | -1.10 | 24.0 | 1.87 | 1.06 | 3.86 |
| 20-40 m | 2695 | 13.09 | 10.93 | 22.46 | -0.19 | 35.6 | 3.31 | 1.79 | 6.88 |
| 40+ m | 876 | 22.72 | 21.93 | 34.59 | -14.51 | 43.7 | 4.52 | 2.74 | 9.57 |

### Position error, clean/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 4 | 0.24 | 0.20 | 0.41 | 0.19 | 2.3 | 0.95 | 0.94 | 0.99 |
| 10-20 m | 36 | 2.98 | 2.44 | 5.89 | 2.97 | 13.2 | 1.92 | 1.45 | 4.38 |
| 20-40 m | 131 | 21.34 | 11.79 | 54.11 | 20.67 | 37.3 | 5.62 | 3.86 | 12.54 |
| 40+ m | 20 | 38.41 | 35.34 | 84.29 | -0.88 | 64.3 | 5.04 | 1.97 | 12.43 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0012/clean: too little of one of the lane lines is visible

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 0008 | realistic | 4.75 | 29.0 | road texture/lines tracked on only 31% of steps |
| 0013 | realistic | 3.79 | 67.7 | road texture/lines tracked on only 60% of steps; recovered camera height 0.34 m (true 1.65 m) |
| 0019 | realistic | 2.78 | 88.2 | recovered camera height 0.39 m (true 1.65 m) |
| 0010 | oracle | 2.06 | 8.2 | – |
| 0010 | realistic | 1.77 | 12.9 | recovered camera height 2.23 m (true 1.65 m) |
| 0018 | realistic | 1.51 | 26.1 | recovered camera height 1.96 m (true 1.65 m) |
| 0018 | oracle | 1.28 | 18.5 | – |
| 0008 | oracle | 1.28 | 6.1 | – |
| 0007 | realistic | 1.23 | 15.1 | turns 83 degrees over the sequence |
| 0014 | realistic_lowconf | 1.10 | 11.1 | turns 91 degrees over the sequence |
| 0014 | oracle | 1.05 | 9.9 | turns 91 degrees over the sequence |
| 0015 | realistic | 1.02 | 64.6 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 0.68 m (true 1.65 m) |
| 0007 | oracle | 0.92 | 10.5 | turns 83 degrees over the sequence |
| 0013 | oracle | 0.91 | 12.3 | – |
| 0019 | oracle | 0.72 | 27.8 | – |
| 0006 | realistic | 0.71 | 36.4 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 1.09 m (true 1.65 m); turns 80 degrees over the sequence |
| 0015 | oracle | 0.67 | 40.6 | camera car mostly stopped (median speed under 2 m/s) |
| 0016 | realistic | 0.35 | – | camera car mostly stopped (median speed under 2 m/s); recovered camera height 0.93 m (true 1.65 m) |
| 0016 | oracle | 0.33 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0006 | oracle | 0.23 | 5.4 | camera car mostly stopped (median speed under 2 m/s); turns 80 degrees over the sequence |
| 0012 | oracle | 0.01 | – | camera car mostly stopped (median speed under 2 m/s) |
