# Real-world measurement accuracy: kitti_tune

Commit `6a33b5e` · 2026-12-11T18:32:44+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti --split tune --variants clean` · 215 s

Sequences (10): 0000, 0001, 0002, 0003, 0004, 0005, 0009, 0011, 0017, 0020

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 9 | 1.14 | 11.2 | 3.18 | 0.689 (n=6095) | 0.749 |
| clean/realistic | 9 | 2.07 | 23.7 | 3.51 | 0.564 (n=6052) | 0.737 |

### Position error, clean/oracle (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 412 | 1.53 | 1.33 | 2.57 | 1.52 | 15.3 | 0.75 | 0.71 | 1.37 |
| 10-20 m | 2479 | 1.74 | 1.38 | 3.29 | 1.24 | 9.3 | 0.67 | 0.51 | 1.36 |
| 20-40 m | 5441 | 5.38 | 3.60 | 10.99 | 2.87 | 12.5 | 1.50 | 0.77 | 3.32 |
| 40+ m | 3606 | 12.40 | 9.03 | 25.66 | -0.96 | 17.0 | 2.54 | 1.32 | 6.61 |

### Position error, clean/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 413 | 1.91 | 1.78 | 3.16 | -1.14 | 19.8 | 1.02 | 0.81 | 2.85 |
| 10-20 m | 2478 | 4.43 | 3.81 | 8.01 | -2.81 | 24.6 | 1.64 | 1.00 | 3.53 |
| 20-40 m | 5317 | 8.82 | 7.08 | 17.66 | -3.99 | 25.1 | 2.61 | 1.23 | 5.86 |
| 40+ m | 3593 | 16.27 | 12.99 | 33.63 | -12.57 | 24.7 | 3.66 | 1.92 | 8.65 |

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 0003 | realistic | 7.19 | 59.4 | road texture/lines tracked on only 52% of steps; recovered camera height 0.96 m (true 1.65 m) |
| 0001 | realistic | 3.43 | 49.5 | recovered camera height 0.92 m (true 1.65 m); turns 74 degrees over the sequence |
| 0000 | realistic | 2.30 | 48.8 | recovered camera height 0.84 m (true 1.65 m) |
| 0020 | oracle | 2.26 | 29.0 | – |
| 0009 | realistic | 2.15 | 21.7 | turns 182 degrees over the sequence |
| 0011 | realistic | 2.01 | 39.4 | recovered camera height 1.18 m (true 1.65 m); focal length 403 px (true 722 px) |
| 0020 | realistic | 1.84 | 22.0 | recovered camera height 1.16 m (true 1.65 m) |
| 0005 | realistic | 1.20 | 7.6 | – |
| 0004 | oracle | 1.16 | 7.8 | turns 75 degrees over the sequence |
| 0004 | realistic | 1.10 | 7.8 | turns 75 degrees over the sequence |
| 0017 | oracle | 0.97 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0001 | oracle | 0.96 | 10.5 | turns 74 degrees over the sequence |
| 0005 | oracle | 0.93 | 6.2 | – |
| 0003 | oracle | 0.82 | 5.9 | – |
| 0009 | oracle | 0.77 | 7.3 | turns 182 degrees over the sequence |
| 0011 | oracle | 0.73 | 10.7 | – |
| 0000 | oracle | 0.56 | 11.4 | – |
| 0017 | realistic | 0.44 | – | camera car mostly stopped (median speed under 2 m/s); recovered camera height 0.96 m (true 1.65 m) |
| 0002 | oracle | 0.28 | 4.5 | camera car mostly stopped (median speed under 2 m/s) |
| 0002 | realistic | 0.25 | 4.9 | camera car mostly stopped (median speed under 2 m/s) |
