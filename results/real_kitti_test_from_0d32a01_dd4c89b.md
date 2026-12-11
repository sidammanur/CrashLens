# Real-world measurement accuracy: kitti_test_from_0d32a01

Commit `dd4c89b` · 2026-12-11T08:28:42+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti --split test --resummarize data/eval_real/kitti_0d32a01/pairs.json` · 0 s

Sequences (11): 0006, 0007, 0008, 0010, 0012, 0013, 0014, 0015, 0016, 0018, 0019

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 11 | 0.90 | 12.9 | 2.83 | 0.812 (n=4017) | – |
| clean/realistic | 6 | 2.48 | 45.4 | 4.03 | 0.747 (n=2693) | – |
| h264_heavy/realistic | 6 | 3.82 | 55.0 | 3.94 | 0.832 (n=2373) | – |
| scale_0.67/realistic | 6 | 2.00 | 44.2 | 4.10 | 0.758 (n=2478) | – |
| scale_0.44/realistic | 6 | 2.36 | 45.0 | 3.96 | 0.774 (n=2398) | – |
| barrel/realistic | 6 | 2.35 | 49.9 | 4.21 | 0.767 (n=2865) | – |
| fps_half/realistic | 6 | 3.16 | 50.8 | 3.56 | 0.746 (n=2562) | – |
| motion_blur/realistic | 6 | 2.26 | 44.1 | 4.67 | 0.821 (n=2129) | – |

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
| 0-10 m | 256 | 2.62 | 3.18 | 3.88 | -2.33 | 37.6 | 0.66 | 0.59 | 1.19 |
| 10-20 m | 794 | 6.60 | 6.46 | 8.92 | -5.66 | 42.6 | 0.68 | 0.38 | 1.70 |
| 20-40 m | 2172 | 15.53 | 12.70 | 22.50 | -9.46 | 45.7 | 1.96 | 0.43 | 2.30 |
| 40+ m | 694 | 28.87 | 28.75 | 41.78 | -25.46 | 58.2 | 3.23 | 0.81 | 7.98 |

### Position error, h264_heavy/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 260 | 2.43 | 2.96 | 3.84 | -2.16 | 36.6 | 1.16 | 0.72 | 2.17 |
| 10-20 m | 711 | 6.69 | 6.69 | 8.97 | -5.97 | 43.5 | 0.75 | 0.35 | 1.80 |
| 20-40 m | 1868 | 16.02 | 13.27 | 23.48 | -10.54 | 48.9 | 1.70 | 0.67 | 2.00 |
| 40+ m | 510 | 30.40 | 29.13 | 42.48 | -29.45 | 58.3 | 2.00 | 0.81 | 4.36 |

### Position error, scale_0.67/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 182 | 3.48 | 3.57 | 4.45 | -3.47 | 42.0 | 0.95 | 0.56 | 1.51 |
| 10-20 m | 767 | 7.35 | 6.90 | 9.40 | -5.78 | 44.6 | 1.46 | 0.40 | 1.77 |
| 20-40 m | 2007 | 15.15 | 12.92 | 20.14 | -13.10 | 45.7 | 1.40 | 0.52 | 3.64 |
| 40+ m | 637 | 28.11 | 28.51 | 42.41 | -26.49 | 58.6 | 2.11 | 1.14 | 4.86 |

### Position error, scale_0.44/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 155 | 3.32 | 3.10 | 4.51 | -3.28 | 36.2 | 0.66 | 0.29 | 1.17 |
| 10-20 m | 751 | 8.00 | 6.74 | 10.37 | -5.30 | 44.5 | 1.75 | 0.43 | 1.71 |
| 20-40 m | 1974 | 15.70 | 12.78 | 23.32 | -11.57 | 45.6 | 1.38 | 0.46 | 2.52 |
| 40+ m | 600 | 29.53 | 29.41 | 43.22 | -28.00 | 60.2 | 2.80 | 1.43 | 5.06 |

### Position error, barrel/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 461 | 1.90 | 1.94 | 3.46 | -1.13 | 30.1 | 0.94 | 0.59 | 2.17 |
| 10-20 m | 822 | 6.98 | 6.63 | 9.65 | -5.28 | 43.0 | 1.15 | 0.30 | 2.29 |
| 20-40 m | 2153 | 16.48 | 12.68 | 22.07 | -10.83 | 45.2 | 2.90 | 0.47 | 4.81 |
| 40+ m | 687 | 30.19 | 29.81 | 43.60 | -27.41 | 58.9 | 3.27 | 1.25 | 7.12 |

### Position error, fps_half/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 249 | 2.54 | 3.03 | 3.92 | -2.43 | 36.7 | 0.78 | 0.44 | 1.44 |
| 10-20 m | 760 | 6.82 | 6.78 | 9.36 | -6.19 | 43.9 | 0.79 | 0.34 | 2.03 |
| 20-40 m | 2038 | 14.11 | 12.80 | 20.56 | -12.89 | 45.4 | 1.51 | 0.36 | 2.27 |
| 40+ m | 645 | 28.39 | 27.52 | 41.88 | -26.76 | 57.6 | 2.42 | 0.95 | 7.49 |

### Position error, motion_blur/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 295 | 2.43 | 2.92 | 3.87 | -2.13 | 36.9 | 0.71 | 0.46 | 1.59 |
| 10-20 m | 746 | 6.43 | 6.42 | 8.77 | -5.90 | 42.3 | 0.68 | 0.28 | 1.95 |
| 20-40 m | 1480 | 15.11 | 11.55 | 20.69 | -7.93 | 42.0 | 2.18 | 0.58 | 1.85 |
| 40+ m | 272 | 26.02 | 26.75 | 41.93 | -26.02 | 61.1 | 1.89 | 1.30 | 3.63 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0007/clean: too little paint on one of the lane lines
- 0007/h264_heavy: too little paint on one of the lane lines
- 0007/scale_0.67: too little paint on one of the lane lines
- 0007/scale_0.44: too little paint on one of the lane lines
- 0007/barrel: too little paint on one of the lane lines
- 0007/fps_half: too little paint on one of the lane lines
- 0007/motion_blur: too little paint on one of the lane lines
- 0012/clean: found paint on one side only
- 0012/h264_heavy: found paint on one side only
- 0012/scale_0.67: found paint on one side only
- 0012/scale_0.44: found paint on one side only
- 0012/barrel: found paint on one side only
- 0012/fps_half: found paint on one side only
- 0012/motion_blur: found paint on one side only
- 0013/clean: the lines don't meet near the middle of the picture (not this lane)
- 0013/h264_heavy: the lines don't meet near the middle of the picture (not this lane)
- 0013/scale_0.67: the lines don't meet near the middle of the picture (not this lane)
- 0013/scale_0.44: the lines don't meet near the middle of the picture (not this lane)
- 0013/barrel: the lines don't meet near the middle of the picture (not this lane)
- 0013/fps_half: the lines don't meet near the middle of the picture (not this lane)
- 0013/motion_blur: the lines don't meet near the middle of the picture (not this lane)
- 0014/clean: the lines don't meet near the middle of the picture (not this lane)
- 0014/h264_heavy: the lines don't meet near the middle of the picture (not this lane)
- 0014/scale_0.67: the lines don't meet near the middle of the picture (not this lane)
- 0014/scale_0.44: the lines don't meet near the middle of the picture (not this lane)
- 0014/barrel: the lines don't meet near the middle of the picture (not this lane)
- 0014/fps_half: the lines don't meet near the middle of the picture (not this lane)
- 0014/motion_blur: the lines don't meet near the middle of the picture (not this lane)
- 0015/clean: the lines don't meet near the middle of the picture (not this lane)
- 0015/h264_heavy: the lines don't meet near the middle of the picture (not this lane)
- 0015/scale_0.67: the lines don't meet near the middle of the picture (not this lane)
- 0015/scale_0.44: the lines don't meet near the middle of the picture (not this lane)
- 0015/barrel: the lines don't meet near the middle of the picture (not this lane)
- 0015/fps_half: the lines don't meet near the middle of the picture (not this lane)
- 0015/motion_blur: the lines don't meet near the middle of the picture (not this lane)

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 0010 | realistic | 5.57 | 41.5 | – |
| 0008 | realistic | 5.26 | 39.8 | road texture/lines tracked on only 33% of steps; recovered camera height 1.17 m (true 1.65 m) |
| 0018 | realistic | 3.28 | 53.6 | recovered camera height 1.08 m (true 1.65 m) |
| 0010 | oracle | 2.06 | 8.2 | – |
| 0018 | oracle | 1.28 | 18.5 | – |
| 0008 | oracle | 1.28 | 6.1 | – |
| 0019 | realistic | 1.23 | 45.7 | – |
| 0014 | oracle | 1.05 | 9.9 | turns 91 degrees over the sequence |
| 0006 | realistic | 0.95 | 50.2 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 1.18 m (true 1.65 m); turns 80 degrees over the sequence |
| 0007 | oracle | 0.92 | 10.5 | turns 83 degrees over the sequence |
| 0013 | oracle | 0.91 | 12.3 | – |
| 0019 | oracle | 0.72 | 27.8 | – |
| 0015 | oracle | 0.67 | 40.6 | camera car mostly stopped (median speed under 2 m/s) |
| 0016 | oracle | 0.33 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0006 | oracle | 0.23 | 5.4 | camera car mostly stopped (median speed under 2 m/s); turns 80 degrees over the sequence |
| 0016 | realistic | 0.04 | – | camera car mostly stopped (median speed under 2 m/s); recovered camera height 1.07 m (true 1.65 m) |
| 0012 | oracle | 0.01 | – | camera car mostly stopped (median speed under 2 m/s) |
