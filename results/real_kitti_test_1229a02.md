# Real-world measurement accuracy: kitti_test

Commit `1229a02` · 2026-12-11T18:55:25+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti --split test` · 1430 s

Sequences (11): 0006, 0007, 0008, 0010, 0012, 0013, 0014, 0015, 0016, 0018, 0019

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 11 | 0.90 | 12.9 | 2.83 | 0.812 (n=4017) | 0.792 |
| clean/realistic | 9 | 2.15 | 29.5 | 3.23 | 0.511 (n=3627) | 0.716 |
| h264_heavy/realistic | 9 | 3.26 | 43.8 | 3.22 | 0.728 (n=3457) | 0.686 |
| scale_0.67/realistic | 9 | 1.71 | 26.0 | 3.08 | 0.462 (n=3606) | 0.721 |
| scale_0.44/realistic | 9 | 1.80 | 31.7 | 3.98 | 0.545 (n=3579) | 0.721 |
| barrel/realistic | 9 | 2.90 | 38.0 | 2.98 | 0.573 (n=4478) | 0.777 |
| fps_half/realistic | 9 | 2.61 | 41.3 | 3.43 | 0.539 (n=3643) | 0.701 |
| motion_blur/realistic | 9 | 1.98 | 25.0 | 2.90 | 0.736 (n=3138) | 0.637 |
| clean/realistic_lowconf | 1 | 1.58 | 30.2 | 2.84 | 0.474 (n=19) | 0.582 |
| h264_heavy/realistic_lowconf | 1 | 2.23 | 37.0 | 2.92 | 0.647 (n=34) | 0.780 |
| scale_0.67/realistic_lowconf | 1 | 1.73 | 29.9 | 2.91 | 0.500 (n=28) | 0.696 |
| scale_0.44/realistic_lowconf | 1 | 1.54 | 25.0 | 3.22 | 0.481 (n=27) | 0.714 |
| barrel/realistic_lowconf | 1 | 1.50 | 25.6 | 2.69 | 0.441 (n=34) | 0.749 |
| fps_half/realistic_lowconf | 1 | 3.41 | 65.2 | 2.18 | 0.607 (n=28) | 0.661 |
| motion_blur/realistic_lowconf | 1 | 1.70 | 31.8 | 2.95 | 0.562 (n=32) | 0.784 |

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
| 0-10 m | 414 | 2.01 | 1.57 | 4.44 | 0.12 | 19.0 | 2.23 | 2.82 | 4.29 |
| 10-20 m | 1280 | 4.52 | 3.82 | 7.89 | -1.10 | 24.0 | 1.89 | 1.31 | 3.87 |
| 20-40 m | 2806 | 13.46 | 11.38 | 23.15 | -0.41 | 36.1 | 3.19 | 1.76 | 6.92 |
| 40+ m | 1095 | 25.37 | 24.06 | 38.72 | -17.45 | 47.0 | 3.83 | 2.67 | 8.67 |

### Position error, h264_heavy/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 486 | 1.80 | 1.62 | 3.98 | 0.59 | 19.4 | 1.19 | 0.99 | 2.44 |
| 10-20 m | 1314 | 3.61 | 3.00 | 5.79 | -1.26 | 19.2 | 0.99 | 0.70 | 2.10 |
| 20-40 m | 2464 | 11.17 | 7.88 | 20.75 | -1.90 | 30.1 | 2.16 | 1.04 | 5.72 |
| 40+ m | 855 | 26.22 | 24.90 | 41.34 | -20.37 | 49.7 | 3.55 | 2.32 | 7.48 |

### Position error, scale_0.67/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 307 | 1.73 | 1.16 | 5.02 | -0.29 | 13.6 | 1.79 | 1.59 | 3.20 |
| 10-20 m | 1280 | 4.19 | 3.65 | 7.01 | -0.78 | 22.4 | 2.04 | 1.32 | 4.65 |
| 20-40 m | 2836 | 13.94 | 11.81 | 24.99 | 0.07 | 37.8 | 3.10 | 1.67 | 7.88 |
| 40+ m | 974 | 29.31 | 27.83 | 45.18 | -18.02 | 52.5 | 4.22 | 3.12 | 8.47 |

### Position error, scale_0.44/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 265 | 1.72 | 1.23 | 5.01 | -0.66 | 14.4 | 2.08 | 2.38 | 2.82 |
| 10-20 m | 1354 | 4.42 | 3.96 | 6.99 | -1.61 | 25.0 | 2.04 | 1.68 | 3.66 |
| 20-40 m | 2787 | 15.78 | 12.02 | 25.32 | 0.10 | 41.0 | 3.14 | 1.54 | 8.20 |
| 40+ m | 911 | 31.03 | 30.44 | 48.09 | -16.77 | 56.7 | 4.23 | 3.21 | 7.78 |

### Position error, barrel/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 1195 | 1.90 | 1.47 | 4.67 | 1.19 | 21.2 | 1.59 | 1.25 | 3.34 |
| 10-20 m | 1360 | 4.29 | 3.73 | 6.75 | -0.40 | 24.0 | 1.74 | 1.11 | 3.65 |
| 20-40 m | 2978 | 13.36 | 10.54 | 22.50 | -0.09 | 36.1 | 3.53 | 1.64 | 8.81 |
| 40+ m | 1128 | 26.60 | 25.83 | 40.34 | -18.34 | 51.2 | 4.07 | 2.87 | 9.30 |

### Position error, fps_half/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 423 | 1.95 | 1.59 | 4.16 | 0.32 | 19.4 | 1.67 | 1.09 | 3.38 |
| 10-20 m | 1264 | 4.19 | 3.75 | 6.64 | -1.25 | 24.1 | 1.56 | 1.01 | 3.24 |
| 20-40 m | 2724 | 12.10 | 11.23 | 20.09 | -2.87 | 35.4 | 2.81 | 1.39 | 6.92 |
| 40+ m | 1050 | 25.04 | 23.42 | 38.65 | -18.46 | 46.5 | 3.63 | 2.33 | 8.23 |

### Position error, motion_blur/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 504 | 1.97 | 1.72 | 4.25 | 0.59 | 21.1 | 1.24 | 0.96 | 2.59 |
| 10-20 m | 1292 | 3.74 | 3.09 | 5.81 | -1.24 | 19.6 | 1.07 | 0.73 | 2.41 |
| 20-40 m | 2058 | 11.66 | 7.48 | 21.34 | -0.92 | 28.2 | 2.80 | 1.02 | 8.46 |
| 40+ m | 509 | 26.42 | 27.98 | 41.53 | -18.12 | 53.6 | 4.53 | 2.36 | 8.16 |

### Position error, clean/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 4 | 0.99 | 0.97 | 1.21 | -0.99 | 10.7 | 0.15 | 0.17 | 0.24 |
| 10-20 m | 36 | 4.95 | 4.61 | 8.10 | -4.94 | 27.4 | 1.59 | 1.65 | 2.77 |
| 20-40 m | 132 | 16.29 | 16.24 | 23.27 | -16.29 | 53.3 | 4.03 | 3.64 | 8.18 |
| 40+ m | 66 | 44.29 | 51.48 | 53.53 | -44.29 | 76.3 | 4.14 | 4.05 | 6.58 |

### Position error, h264_heavy/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 9 | 0.85 | 0.75 | 1.47 | -0.35 | 11.3 | 0.39 | 0.34 | 0.79 |
| 10-20 m | 63 | 5.57 | 5.60 | 7.94 | -5.57 | 35.0 | 1.02 | 0.41 | 2.69 |
| 20-40 m | 146 | 15.46 | 14.97 | 22.97 | -15.46 | 53.1 | 3.60 | 3.34 | 6.90 |
| 40+ m | 53 | 40.20 | 38.71 | 53.22 | -40.20 | 73.6 | 4.64 | 4.89 | 7.58 |

### Position error, scale_0.67/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 7 | 1.10 | 1.07 | 1.65 | -0.73 | 12.2 | 0.48 | 0.45 | 0.76 |
| 10-20 m | 47 | 4.83 | 4.68 | 7.92 | -4.83 | 29.3 | 1.27 | 0.69 | 2.85 |
| 20-40 m | 153 | 15.77 | 15.61 | 22.72 | -15.77 | 52.6 | 4.07 | 4.31 | 7.27 |
| 40+ m | 50 | 42.59 | 42.25 | 53.72 | -42.59 | 74.1 | 4.83 | 4.89 | 7.50 |

### Position error, scale_0.44/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 4 | 1.02 | 0.98 | 1.27 | -1.02 | 10.7 | 0.64 | 0.68 | 0.71 |
| 10-20 m | 41 | 4.95 | 4.95 | 7.97 | -4.95 | 30.4 | 1.29 | 0.60 | 2.86 |
| 20-40 m | 143 | 15.33 | 14.39 | 22.78 | -15.33 | 51.6 | 4.09 | 3.94 | 7.33 |
| 40+ m | 17 | 36.24 | 36.78 | 45.09 | -36.24 | 71.0 | 6.84 | 7.36 | 7.61 |

### Position error, barrel/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 19 | 1.92 | 1.23 | 3.73 | 1.50 | 17.7 | 0.38 | 0.35 | 0.70 |
| 10-20 m | 55 | 4.15 | 3.97 | 6.63 | -4.13 | 25.8 | 1.63 | 1.54 | 2.43 |
| 20-40 m | 149 | 14.94 | 13.86 | 22.42 | -14.94 | 48.9 | 4.60 | 4.16 | 9.82 |
| 40+ m | 78 | 42.65 | 49.23 | 52.49 | -42.65 | 74.5 | 4.78 | 4.71 | 6.90 |

### Position error, fps_half/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 10 | 1.31 | 1.32 | 2.00 | -1.31 | 15.1 | 0.45 | 0.44 | 0.61 |
| 10-20 m | 62 | 5.12 | 4.73 | 7.77 | -5.12 | 32.3 | 1.01 | 0.53 | 2.71 |
| 20-40 m | 144 | 16.19 | 15.98 | 22.98 | -16.19 | 53.7 | 3.48 | 3.23 | 7.17 |
| 40+ m | 76 | 42.18 | 45.30 | 52.93 | -42.18 | 74.7 | 5.26 | 4.73 | 8.58 |

### Position error, motion_blur/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 12 | 1.18 | 1.14 | 1.77 | -1.01 | 13.7 | 0.58 | 0.61 | 0.83 |
| 10-20 m | 72 | 4.97 | 4.82 | 7.58 | -4.97 | 30.8 | 0.87 | 0.35 | 2.49 |
| 20-40 m | 115 | 14.55 | 13.75 | 22.00 | -14.55 | 48.5 | 4.05 | 4.13 | 7.40 |
| 40+ m | 26 | 34.61 | 31.68 | 45.19 | -34.61 | 68.8 | 5.91 | 6.32 | 7.58 |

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
| 0008 | realistic | 4.75 | 29.0 | road texture/lines tracked on only 31% of steps |
| 0013 | realistic | 3.79 | 67.7 | road texture/lines tracked on only 60% of steps; recovered camera height 0.34 m (true 1.65 m) |
| 0019 | realistic | 2.78 | 88.2 | recovered camera height 0.39 m (true 1.65 m) |
| 0010 | oracle | 2.06 | 8.2 | – |
| 0010 | realistic | 1.77 | 12.9 | recovered camera height 2.23 m (true 1.65 m) |
| 0014 | realistic_lowconf | 1.58 | 30.2 | turns 91 degrees over the sequence |
| 0018 | realistic | 1.51 | 26.1 | recovered camera height 1.96 m (true 1.65 m) |
| 0018 | oracle | 1.28 | 18.5 | – |
| 0008 | oracle | 1.28 | 6.1 | – |
| 0007 | realistic | 1.23 | 15.1 | turns 83 degrees over the sequence |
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
