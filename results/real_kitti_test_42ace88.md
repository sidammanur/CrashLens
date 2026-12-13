# Real-world measurement accuracy: kitti_test

Commit `42ace88` · 2026-12-13T02:56:18+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti --split test` · 538 s

Sequences (11): 0006, 0007, 0008, 0010, 0012, 0013, 0014, 0015, 0016, 0018, 0019

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 11 | 0.90 | 12.9 | 2.83 | 0.812 (n=4017) | 0.792 |
| clean/realistic | 9 | 1.30 | 20.4 | 3.02 | 0.805 (n=3890) | 0.780 |
| h264_heavy/realistic | 9 | 1.99 | 28.6 | 3.50 | 0.738 (n=3773) | 0.757 |
| scale_0.67/realistic | 9 | 1.17 | 20.3 | 3.34 | 0.480 (n=3850) | 0.775 |
| scale_0.44/realistic | 9 | 1.52 | 28.7 | 3.17 | 0.543 (n=3776) | 0.764 |
| barrel/realistic | 9 | 1.21 | 20.0 | 2.51 | 0.751 (n=4745) | 0.841 |
| fps_half/realistic | 9 | 2.42 | 40.6 | 3.46 | 0.667 (n=3798) | 0.745 |
| motion_blur/realistic | 9 | 1.37 | 20.3 | 2.67 | 0.665 (n=3294) | 0.670 |
| clean/realistic_lowconf | 1 | 1.07 | 10.8 | 9.19 | 0.526 (n=19) | 0.582 |
| h264_heavy/realistic_lowconf | 1 | 1.26 | 20.4 | 10.27 | 0.647 (n=34) | 0.753 |
| scale_0.67/realistic_lowconf | 1 | 4.22 | 84.1 | 6.26 | 0.000 (n=17) | 0.524 |
| scale_0.44/realistic_lowconf | 1 | 2.75 | 58.7 | 7.74 | 0.125 (n=24) | 0.551 |
| barrel/realistic_lowconf | 1 | 1.23 | 28.9 | 6.70 | 0.576 (n=33) | 0.749 |
| fps_half/realistic_lowconf | 1 | 0.72 | 9.9 | 6.56 | 0.536 (n=28) | 0.661 |
| motion_blur/realistic_lowconf | 1 | 1.23 | 17.5 | 6.67 | 0.600 (n=30) | 0.753 |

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
| 0-10 m | 414 | 1.72 | 1.53 | 3.64 | 0.56 | 18.1 | 1.20 | 1.22 | 2.47 |
| 10-20 m | 1280 | 3.34 | 2.91 | 5.42 | -1.07 | 20.4 | 0.78 | 0.50 | 1.69 |
| 20-40 m | 3182 | 10.15 | 7.96 | 19.21 | -1.62 | 29.9 | 1.55 | 0.59 | 3.82 |
| 40+ m | 1440 | 20.86 | 18.59 | 36.38 | -10.47 | 37.9 | 3.46 | 1.46 | 6.54 |

### Position error, h264_heavy/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 486 | 1.66 | 1.54 | 3.69 | 0.83 | 18.3 | 1.26 | 1.23 | 2.58 |
| 10-20 m | 1314 | 3.00 | 2.68 | 5.17 | -0.90 | 18.0 | 1.00 | 0.69 | 1.88 |
| 20-40 m | 2885 | 9.00 | 6.83 | 18.91 | -0.62 | 27.6 | 2.03 | 0.96 | 4.59 |
| 40+ m | 1158 | 19.71 | 18.61 | 38.67 | -8.93 | 36.0 | 2.93 | 1.81 | 6.20 |

### Position error, scale_0.67/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 307 | 1.45 | 1.28 | 3.23 | -0.25 | 15.2 | 1.54 | 1.86 | 2.70 |
| 10-20 m | 1280 | 3.72 | 3.31 | 6.39 | -1.22 | 21.3 | 2.26 | 1.60 | 4.43 |
| 20-40 m | 3143 | 11.90 | 9.90 | 23.10 | -0.90 | 35.3 | 2.92 | 2.44 | 5.31 |
| 40+ m | 1232 | 24.13 | 22.15 | 40.55 | -12.55 | 47.3 | 4.86 | 2.59 | 10.30 |

### Position error, scale_0.44/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 266 | 1.54 | 1.33 | 3.15 | -0.40 | 15.8 | 1.24 | 1.42 | 2.32 |
| 10-20 m | 1333 | 3.71 | 3.53 | 6.41 | -2.13 | 23.1 | 1.90 | 1.07 | 3.56 |
| 20-40 m | 3058 | 12.24 | 10.71 | 21.14 | -4.11 | 40.3 | 3.10 | 2.01 | 7.78 |
| 40+ m | 1172 | 22.96 | 22.83 | 39.78 | -17.44 | 47.4 | 3.80 | 2.40 | 7.40 |

### Position error, barrel/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 1199 | 2.07 | 1.29 | 4.91 | 1.72 | 18.9 | 1.27 | 1.09 | 2.38 |
| 10-20 m | 1360 | 2.87 | 2.62 | 4.93 | -0.75 | 17.8 | 0.91 | 0.64 | 2.14 |
| 20-40 m | 3351 | 9.00 | 6.88 | 18.04 | -1.96 | 27.0 | 1.68 | 0.81 | 3.94 |
| 40+ m | 1533 | 19.13 | 17.71 | 37.08 | -8.67 | 34.7 | 2.83 | 1.57 | 6.67 |

### Position error, fps_half/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 423 | 1.69 | 1.42 | 3.87 | 0.70 | 17.1 | 1.55 | 1.36 | 2.68 |
| 10-20 m | 1264 | 2.87 | 2.66 | 5.08 | -1.11 | 17.9 | 1.28 | 1.12 | 2.23 |
| 20-40 m | 2984 | 8.80 | 7.27 | 17.31 | -2.31 | 28.1 | 1.93 | 1.00 | 5.17 |
| 40+ m | 1323 | 20.17 | 18.16 | 39.08 | -12.94 | 34.2 | 2.76 | 1.56 | 6.45 |

### Position error, motion_blur/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 504 | 1.75 | 1.50 | 3.81 | 0.78 | 18.0 | 1.78 | 1.40 | 3.28 |
| 10-20 m | 1292 | 3.32 | 3.00 | 5.45 | -1.09 | 20.3 | 1.13 | 0.56 | 2.56 |
| 20-40 m | 2250 | 8.84 | 7.78 | 15.28 | -2.32 | 29.3 | 2.15 | 1.12 | 4.97 |
| 40+ m | 605 | 21.86 | 22.14 | 34.39 | -15.45 | 46.2 | 3.63 | 3.47 | 5.90 |

### Position error, clean/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 4 | 0.24 | 0.28 | 0.39 | 0.24 | 3.0 | 1.57 | 1.57 | 1.60 |
| 10-20 m | 36 | 3.07 | 2.74 | 6.14 | 3.06 | 15.0 | 1.93 | 1.94 | 3.52 |
| 20-40 m | 132 | 19.19 | 10.85 | 44.94 | 18.57 | 41.2 | 5.48 | 3.23 | 10.20 |
| 40+ m | 28 | 39.26 | 39.02 | 61.98 | 8.59 | 65.8 | 5.01 | 3.93 | 9.31 |

### Position error, h264_heavy/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 9 | 2.01 | 1.87 | 2.29 | 2.01 | 23.5 | 1.27 | 1.20 | 1.56 |
| 10-20 m | 63 | 2.86 | 2.60 | 4.38 | 2.86 | 18.9 | 1.55 | 1.00 | 3.50 |
| 20-40 m | 139 | 19.99 | 7.93 | 62.64 | 19.56 | 26.9 | 4.21 | 3.29 | 10.04 |
| 40+ m | 30 | 15.79 | 14.84 | 24.45 | 10.04 | 28.0 | 2.72 | 2.20 | 4.59 |

### Position error, scale_0.67/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 7 | 2.11 | 1.92 | 3.29 | -2.11 | 20.8 | 6.87 | 6.84 | 7.83 |
| 10-20 m | 44 | 8.32 | 4.78 | 23.30 | 6.82 | 27.7 | 10.18 | 7.97 | 18.73 |
| 20-40 m | 91 | 25.44 | 18.95 | 47.09 | 20.18 | 63.2 | 5.18 | 5.53 | 8.83 |
| 40+ m | 17 | 10.84 | 7.85 | 20.16 | 7.22 | 17.1 | 3.33 | 3.49 | 4.92 |

### Position error, scale_0.44/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 4 | 2.18 | 1.94 | 3.33 | 1.18 | 21.7 | 7.59 | 7.47 | 9.35 |
| 10-20 m | 37 | 11.37 | 7.01 | 27.54 | 9.68 | 56.7 | 10.88 | 7.61 | 24.72 |
| 20-40 m | 98 | 21.84 | 11.29 | 64.55 | 16.51 | 32.7 | 6.58 | 5.76 | 13.27 |
| 40+ m | 16 | 9.15 | 9.97 | 12.26 | -9.15 | 20.2 | 6.43 | 6.64 | 7.05 |

### Position error, barrel/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 19 | 2.72 | 2.18 | 4.64 | 2.72 | 31.4 | 2.51 | 2.37 | 3.32 |
| 10-20 m | 55 | 3.71 | 3.42 | 6.61 | 3.71 | 20.6 | 1.82 | 1.64 | 3.13 |
| 20-40 m | 148 | 20.06 | 14.80 | 45.15 | 19.77 | 62.4 | 6.07 | 3.60 | 20.22 |
| 40+ m | 38 | 28.96 | 19.14 | 55.77 | 11.84 | 35.8 | 4.51 | 3.69 | 7.96 |

### Position error, fps_half/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 10 | 0.82 | 0.82 | 1.54 | 0.74 | 10.0 | 1.99 | 1.88 | 2.40 |
| 10-20 m | 62 | 3.14 | 2.66 | 5.21 | 3.13 | 18.6 | 1.90 | 1.81 | 2.54 |
| 20-40 m | 144 | 16.35 | 9.69 | 41.88 | 15.92 | 30.9 | 5.04 | 2.99 | 8.98 |
| 40+ m | 40 | 23.14 | 21.20 | 48.70 | 18.42 | 41.6 | 7.07 | 8.77 | 10.83 |

### Position error, motion_blur/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 12 | 0.96 | 1.24 | 1.59 | 0.96 | 13.2 | 1.23 | 1.38 | 1.53 |
| 10-20 m | 72 | 3.02 | 2.70 | 5.13 | 3.02 | 19.7 | 1.48 | 1.13 | 2.67 |
| 20-40 m | 108 | 10.54 | 6.61 | 21.69 | 8.00 | 23.1 | 4.81 | 3.57 | 16.42 |
| 40+ m | 20 | 19.86 | 15.75 | 31.91 | 6.21 | 30.4 | 6.49 | 6.79 | 8.89 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0012/clean: too little of one of the lane lines is visible
- 0012/h264_heavy: too little of one of the lane lines is visible
- 0012/scale_0.67: too little of one of the lane lines is visible
- 0012/scale_0.44: too little of one of the lane lines is visible
- 0012/barrel: too little of one of the lane lines is visible
- 0012/fps_half: too little of one of the lane lines is visible
- 0012/motion_blur: too little of one of the lane lines is visible

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 0013 | realistic | 4.01 | 73.4 | recovered camera height 1.19 m (true 1.65 m); focal length 2672 px (true 722 px) |
| 0010 | oracle | 2.06 | 8.2 | – |
| 0010 | realistic | 1.91 | 13.9 | recovered camera height 2.23 m (true 1.65 m) |
| 0018 | realistic | 1.77 | 28.0 | – |
| 0007 | realistic | 1.42 | 19.0 | turns 83 degrees over the sequence |
| 0018 | oracle | 1.28 | 18.5 | – |
| 0008 | oracle | 1.28 | 6.1 | – |
| 0008 | realistic | 1.11 | 5.8 | – |
| 0014 | realistic_lowconf | 1.07 | 10.8 | turns 91 degrees over the sequence |
| 0014 | oracle | 1.05 | 9.9 | turns 91 degrees over the sequence |
| 0006 | realistic | 1.03 | 60.1 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 0.49 m (true 1.65 m); turns 80 degrees over the sequence |
| 0015 | realistic | 0.96 | 61.0 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 0.66 m (true 1.65 m) |
| 0007 | oracle | 0.92 | 10.5 | turns 83 degrees over the sequence |
| 0013 | oracle | 0.91 | 12.3 | – |
| 0019 | oracle | 0.72 | 27.8 | – |
| 0015 | oracle | 0.67 | 40.6 | camera car mostly stopped (median speed under 2 m/s) |
| 0019 | realistic | 0.54 | 21.2 | – |
| 0016 | oracle | 0.33 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0006 | oracle | 0.23 | 5.4 | camera car mostly stopped (median speed under 2 m/s); turns 80 degrees over the sequence |
| 0016 | realistic | 0.08 | – | camera car mostly stopped (median speed under 2 m/s); focal length 411 px (true 707 px) |
| 0012 | oracle | 0.01 | – | camera car mostly stopped (median speed under 2 m/s) |
