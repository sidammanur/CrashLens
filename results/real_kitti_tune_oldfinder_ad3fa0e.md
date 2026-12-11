# Real-world measurement accuracy: kitti_tune_oldfinder

Commit `ad3fa0e` · 2026-12-11T20:00:11+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti --split tune --variants clean --finder old` · 148 s

Sequences (10): 0000, 0001, 0002, 0003, 0004, 0005, 0009, 0011, 0017, 0020

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 9 | 1.14 | 11.2 | 3.18 | 0.689 (n=6095) | 0.749 |
| clean/realistic | 7 | 2.21 | 25.2 | 4.27 | 0.462 (n=5791) | 0.721 |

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
| 0-10 m | 368 | 2.07 | 1.93 | 3.21 | 0.21 | 24.1 | 1.42 | 0.79 | 3.37 |
| 10-20 m | 2292 | 3.69 | 2.94 | 6.64 | -0.40 | 21.1 | 1.73 | 1.04 | 3.16 |
| 20-40 m | 4875 | 9.69 | 6.79 | 21.81 | 2.88 | 23.6 | 3.38 | 2.09 | 7.60 |
| 40+ m | 2544 | 15.83 | 13.60 | 32.17 | -10.28 | 27.3 | 3.98 | 2.38 | 9.19 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0000/clean: too little paint on one of the lane lines
- 0003/clean: the lines don't meet near the middle of the picture (not this lane)

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 0004 | realistic | 3.69 | 30.0 | road texture/lines tracked on only 54% of steps; recovered camera height 2.00 m (true 1.65 m); turns 75 degrees over the sequence |
| 0020 | realistic | 2.75 | 32.4 | recovered camera height 1.24 m (true 1.65 m); focal length 431 px (true 719 px) |
| 0001 | realistic | 2.59 | 37.3 | recovered camera height 1.04 m (true 1.65 m); turns 74 degrees over the sequence |
| 0009 | realistic | 2.27 | 23.6 | turns 182 degrees over the sequence |
| 0020 | oracle | 2.26 | 29.0 | – |
| 0005 | realistic | 1.64 | 12.9 | – |
| 0011 | realistic | 1.59 | 23.7 | recovered camera height 2.06 m (true 1.65 m) |
| 0004 | oracle | 1.16 | 7.8 | turns 75 degrees over the sequence |
| 0017 | oracle | 0.97 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0001 | oracle | 0.96 | 10.5 | turns 74 degrees over the sequence |
| 0005 | oracle | 0.93 | 6.2 | – |
| 0003 | oracle | 0.82 | 5.9 | – |
| 0009 | oracle | 0.77 | 7.3 | turns 182 degrees over the sequence |
| 0011 | oracle | 0.73 | 10.7 | – |
| 0000 | oracle | 0.56 | 11.4 | – |
| 0002 | oracle | 0.28 | 4.5 | camera car mostly stopped (median speed under 2 m/s) |
| 0002 | realistic | 0.26 | 5.0 | camera car mostly stopped (median speed under 2 m/s) |
| 0017 | realistic | 0.01 | – | camera car mostly stopped (median speed under 2 m/s) |
