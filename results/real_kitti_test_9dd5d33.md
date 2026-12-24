# Real-world measurement accuracy: kitti_test

Commit `9dd5d33` · 2026-12-23T23:58:49+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti --split test` · 4731 s

Sequences (11): 0006, 0007, 0008, 0010, 0012, 0013, 0014, 0015, 0016, 0018, 0019

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 11 | 0.95 | 13.1 | 2.72 | 0.815 (n=4026) | 0.801 |
| clean/realistic | 10 | 1.52 | 29.2 | 2.66 | 0.656 (n=3781) | 0.760 |
| h264_heavy/realistic | 10 | 2.22 | 34.9 | 3.12 | 0.713 (n=3600) | 0.711 |
| scale_0.67/realistic | 10 | 1.62 | 31.5 | 3.11 | 0.511 (n=3751) | 0.748 |
| scale_0.44/realistic | 10 | 2.30 | 39.0 | 3.51 | 0.579 (n=3417) | 0.698 |
| barrel/realistic | 10 | 1.71 | 36.0 | 2.72 | 0.738 (n=4644) | 0.794 |
| fps_half/realistic | 10 | 2.27 | 40.9 | 2.98 | 0.686 (n=3791) | 0.742 |
| motion_blur/realistic | 10 | 1.66 | 30.3 | 2.47 | 0.657 (n=3214) | 0.650 |

### Position error, clean/oracle (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 421 | 1.93 | 1.32 | 4.43 | 1.93 | 15.5 | 1.12 | 0.83 | 2.15 |
| 10-20 m | 1320 | 1.81 | 1.55 | 3.85 | 1.65 | 10.6 | 0.57 | 0.46 | 1.23 |
| 20-40 m | 3453 | 7.41 | 4.50 | 17.34 | 5.98 | 15.0 | 1.44 | 0.43 | 3.80 |
| 40+ m | 1907 | 12.83 | 9.41 | 28.24 | 0.41 | 18.6 | 1.69 | 0.85 | 4.39 |

### Position error, clean/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 400 | 1.92 | 1.63 | 3.72 | 0.19 | 19.3 | 1.56 | 0.80 | 3.94 |
| 10-20 m | 1297 | 4.63 | 4.10 | 8.14 | -2.93 | 26.4 | 1.44 | 0.91 | 3.05 |
| 20-40 m | 3228 | 10.27 | 9.79 | 19.52 | -5.59 | 33.9 | 2.10 | 1.31 | 4.43 |
| 40+ m | 1491 | 19.87 | 17.83 | 35.75 | -12.54 | 34.8 | 2.30 | 1.21 | 5.23 |

### Position error, h264_heavy/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 494 | 2.13 | 1.79 | 4.37 | -0.07 | 21.3 | 1.26 | 0.54 | 2.88 |
| 10-20 m | 1328 | 4.63 | 4.33 | 7.71 | -3.05 | 28.9 | 1.27 | 0.79 | 3.03 |
| 20-40 m | 2834 | 9.91 | 8.69 | 17.96 | -4.04 | 32.1 | 2.16 | 1.12 | 4.79 |
| 40+ m | 968 | 19.39 | 16.32 | 38.94 | -8.63 | 32.7 | 2.00 | 1.40 | 4.56 |

### Position error, scale_0.67/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 304 | 1.87 | 1.65 | 3.18 | -0.80 | 19.3 | 1.74 | 0.87 | 3.52 |
| 10-20 m | 1369 | 4.75 | 4.25 | 8.22 | -2.84 | 27.6 | 2.18 | 1.15 | 4.51 |
| 20-40 m | 3141 | 12.56 | 9.96 | 22.93 | -2.71 | 33.5 | 3.97 | 1.53 | 8.58 |
| 40+ m | 883 | 23.80 | 19.83 | 40.93 | -6.87 | 41.9 | 3.77 | 1.84 | 8.63 |

### Position error, scale_0.44/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 233 | 2.43 | 1.86 | 4.63 | -1.34 | 21.7 | 1.36 | 0.84 | 2.59 |
| 10-20 m | 1291 | 4.99 | 4.85 | 8.35 | -3.30 | 31.7 | 1.66 | 1.27 | 3.90 |
| 20-40 m | 2943 | 11.41 | 9.34 | 20.40 | -3.56 | 34.3 | 3.09 | 1.42 | 8.13 |
| 40+ m | 1132 | 20.27 | 17.35 | 37.82 | -12.96 | 34.9 | 3.22 | 1.66 | 10.24 |

### Position error, barrel/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 1243 | 2.10 | 1.72 | 4.10 | 0.51 | 26.0 | 1.14 | 0.73 | 2.63 |
| 10-20 m | 1453 | 5.13 | 4.88 | 7.85 | -3.40 | 35.5 | 1.26 | 0.83 | 2.82 |
| 20-40 m | 3274 | 10.40 | 9.94 | 19.54 | -6.83 | 36.4 | 2.15 | 1.22 | 6.07 |
| 40+ m | 1358 | 22.20 | 18.07 | 43.54 | -16.00 | 35.2 | 2.60 | 1.71 | 5.20 |

### Position error, fps_half/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 425 | 2.09 | 1.70 | 4.23 | -0.12 | 20.2 | 1.43 | 0.86 | 2.88 |
| 10-20 m | 1301 | 4.67 | 4.35 | 8.13 | -3.02 | 28.2 | 1.36 | 1.21 | 2.90 |
| 20-40 m | 3152 | 10.40 | 9.65 | 20.33 | -5.83 | 33.8 | 2.17 | 1.16 | 5.56 |
| 40+ m | 1350 | 18.41 | 16.65 | 34.08 | -14.62 | 31.3 | 1.93 | 0.95 | 4.42 |

### Position error, motion_blur/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 466 | 1.96 | 1.71 | 3.98 | 0.32 | 20.7 | 1.56 | 0.80 | 3.74 |
| 10-20 m | 1302 | 4.86 | 4.45 | 8.08 | -2.98 | 29.4 | 1.40 | 0.94 | 2.81 |
| 20-40 m | 2311 | 10.84 | 9.58 | 18.86 | -3.80 | 36.7 | 2.79 | 1.26 | 8.94 |
| 40+ m | 552 | 19.23 | 15.20 | 39.48 | -12.25 | 32.3 | 3.03 | 2.08 | 6.65 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0012/clean: found a line on one side only
- 0012/h264_heavy: found a line on one side only
- 0012/scale_0.67: found a line on one side only
- 0012/scale_0.44: found a line on one side only
- 0012/barrel: found a line on one side only
- 0012/fps_half: found a line on one side only
- 0012/motion_blur: found a line on one side only

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 0013 | realistic | 3.62 | 62.0 | recovered camera height 2.67 m (true 1.65 m) |
| 0014 | realistic | 3.43 | 69.0 | recovered camera height 0.87 m (true 1.65 m); turns 91 degrees over the sequence |
| 0010 | oracle | 2.55 | 8.3 | – |
| 0010 | realistic | 1.72 | 10.6 | – |
| 0007 | realistic | 1.71 | 27.2 | recovered camera height 1.20 m (true 1.65 m); turns 83 degrees over the sequence |
| 0018 | realistic | 1.45 | 23.7 | recovered camera height 2.15 m (true 1.65 m) |
| 0006 | realistic | 1.38 | 73.1 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 0.26 m (true 1.65 m); turns 80 degrees over the sequence |
| 0018 | oracle | 1.28 | 17.3 | – |
| 0008 | oracle | 1.26 | 6.3 | – |
| 0019 | realistic | 1.21 | 39.9 | recovered camera height 1.00 m (true 1.65 m) |
| 0014 | oracle | 1.13 | 10.6 | turns 91 degrees over the sequence |
| 0008 | realistic | 1.13 | 5.4 | – |
| 0007 | oracle | 0.94 | 11.1 | turns 83 degrees over the sequence |
| 0013 | oracle | 0.92 | 13.2 | – |
| 0015 | realistic | 0.80 | 47.7 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 0.59 m (true 1.65 m) |
| 0019 | oracle | 0.77 | 28.3 | – |
| 0015 | oracle | 0.67 | 40.2 | camera car mostly stopped (median speed under 2 m/s) |
| 0016 | oracle | 0.33 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0006 | oracle | 0.21 | 5.3 | camera car mostly stopped (median speed under 2 m/s); turns 80 degrees over the sequence |
| 0016 | realistic | 0.07 | – | camera car mostly stopped (median speed under 2 m/s); recovered camera height 0.97 m (true 1.65 m) |
| 0012 | oracle | 0.01 | – | camera car mostly stopped (median speed under 2 m/s) |
