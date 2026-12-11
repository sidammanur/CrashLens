# Real-world measurement accuracy: kitti_tune_app110

Commit `f6e06da` · 2026-12-11T19:47:13+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti --split tune --variants clean --lens app110` · 171 s

Sequences (10): 0000, 0001, 0002, 0003, 0004, 0005, 0009, 0011, 0017, 0020

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 9 | 1.14 | 11.2 | 3.18 | 0.689 (n=6095) | 0.749 |
| clean/realistic | 9 | 2.74 | 34.0 | 3.56 | 0.538 (n=6060) | 0.739 |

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
| 0-10 m | 413 | 2.62 | 2.53 | 4.18 | -2.53 | 29.7 | 0.95 | 0.44 | 2.87 |
| 10-20 m | 2478 | 5.74 | 5.30 | 9.99 | -5.44 | 32.6 | 1.72 | 1.17 | 3.64 |
| 20-40 m | 5338 | 11.01 | 9.67 | 19.73 | -9.29 | 33.0 | 3.04 | 1.30 | 6.43 |
| 40+ m | 3634 | 22.80 | 20.67 | 38.86 | -21.51 | 39.3 | 3.80 | 2.06 | 8.64 |

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 0003 | realistic | 8.52 | 71.7 | recovered camera height 0.95 m (true 1.65 m); focal length 425 px (true 722 px) |
| 0001 | realistic | 4.51 | 64.0 | recovered camera height 0.93 m (true 1.65 m); focal length 443 px (true 722 px); turns 74 degrees over the sequence |
| 0004 | realistic | 4.34 | 36.5 | focal length 446 px (true 722 px); turns 75 degrees over the sequence |
| 0011 | realistic | 3.00 | 58.8 | recovered camera height 1.00 m (true 1.65 m); focal length 403 px (true 722 px) |
| 0005 | realistic | 2.98 | 29.3 | focal length 330 px (true 722 px) |
| 0000 | realistic | 2.89 | 61.2 | recovered camera height 0.84 m (true 1.65 m); focal length 435 px (true 722 px) |
| 0020 | realistic | 2.49 | 32.7 | focal length 455 px (true 719 px) |
| 0020 | oracle | 2.26 | 29.0 | – |
| 0002 | realistic | 1.45 | 33.0 | camera car mostly stopped (median speed under 2 m/s); focal length 431 px (true 722 px) |
| 0004 | oracle | 1.16 | 7.8 | turns 75 degrees over the sequence |
| 0009 | realistic | 0.99 | 10.6 | focal length 435 px (true 722 px); turns 182 degrees over the sequence |
| 0017 | oracle | 0.97 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0001 | oracle | 0.96 | 10.5 | turns 74 degrees over the sequence |
| 0005 | oracle | 0.93 | 6.2 | – |
| 0003 | oracle | 0.82 | 5.9 | – |
| 0009 | oracle | 0.77 | 7.3 | turns 182 degrees over the sequence |
| 0011 | oracle | 0.73 | 10.7 | – |
| 0000 | oracle | 0.56 | 11.4 | – |
| 0002 | oracle | 0.28 | 4.5 | camera car mostly stopped (median speed under 2 m/s) |
| 0017 | realistic | 0.12 | – | camera car mostly stopped (median speed under 2 m/s); recovered camera height 0.97 m (true 1.65 m); focal length 425 px (true 707 px) |
