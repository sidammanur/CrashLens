# Real-world measurement accuracy: KITTI tracking (training, 21 sequences)

Commit `0d32a01` · 2026-12-11T07:07:51+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti` · 4365 s

Dataset: KITTI tracking benchmark, training split (CC BY-NC-SA 3.0).

## Summary by variant and calibration

| Variant / calibration | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|
| clean/oracle | 1.01 | 11.9 | 3.05 | 0.738 (n=10112) | 0.765 |
| clean/realistic | 3.19 | 47.5 | 3.33 | 0.680 (n=8415) | 0.756 |
| h264_heavy/realistic | 4.24 | 55.8 | 3.62 | 0.729 (n=7831) | 0.705 |
| scale_0.67/realistic | 2.86 | 45.7 | 3.48 | 0.592 (n=8246) | 0.749 |
| scale_0.44/realistic | 3.31 | 49.4 | 3.65 | 0.460 (n=8050) | 0.730 |
| barrel/realistic | 3.23 | 51.1 | 3.43 | 0.720 (n=9318) | 0.766 |
| fps_half/realistic | 3.65 | 49.6 | 3.12 | 0.657 (n=8158) | 0.734 |
| motion_blur/realistic | 3.11 | 47.1 | 3.44 | 0.756 (n=7299) | 0.674 |

### Position error, clean/oracle (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 830 | 1.70 | 1.32 | 3.43 | 1.69 | 15.6 | 0.93 | 0.79 | 1.81 |
| 10-20 m | 3795 | 1.77 | 1.42 | 3.45 | 1.39 | 9.6 | 0.64 | 0.49 | 1.30 |
| 20-40 m | 8890 | 6.22 | 3.89 | 14.07 | 4.11 | 13.4 | 1.49 | 0.65 | 3.64 |
| 40+ m | 5461 | 12.39 | 9.17 | 26.31 | -0.63 | 17.6 | 2.26 | 1.17 | 5.65 |

### Position error, clean/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 622 | 2.85 | 3.19 | 4.19 | -2.70 | 37.1 | 0.71 | 0.60 | 1.75 |
| 10-20 m | 3013 | 6.75 | 6.75 | 9.43 | -6.50 | 45.0 | 1.07 | 0.67 | 2.28 |
| 20-40 m | 7094 | 14.47 | 13.20 | 20.59 | -11.83 | 48.6 | 2.23 | 1.26 | 4.04 |
| 40+ m | 3617 | 28.73 | 27.45 | 41.91 | -26.78 | 53.4 | 4.49 | 2.16 | 12.56 |

### Position error, h264_heavy/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 696 | 2.58 | 2.81 | 4.04 | -2.39 | 35.8 | 0.98 | 0.68 | 2.17 |
| 10-20 m | 2899 | 6.68 | 6.73 | 9.40 | -6.50 | 43.1 | 1.04 | 0.71 | 2.09 |
| 20-40 m | 6214 | 14.01 | 13.28 | 20.05 | -12.02 | 47.0 | 1.88 | 1.09 | 3.57 |
| 40+ m | 2720 | 28.51 | 26.20 | 42.80 | -23.49 | 51.8 | 3.63 | 1.89 | 8.62 |

### Position error, scale_0.67/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 518 | 3.02 | 3.02 | 4.19 | -3.00 | 33.3 | 0.90 | 0.63 | 1.96 |
| 10-20 m | 3053 | 6.28 | 6.03 | 9.11 | -5.88 | 40.9 | 1.39 | 0.90 | 2.72 |
| 20-40 m | 6867 | 12.57 | 11.52 | 19.76 | -10.54 | 42.3 | 2.37 | 1.13 | 4.99 |
| 40+ m | 3404 | 25.47 | 25.34 | 42.69 | -23.08 | 53.6 | 4.72 | 2.18 | 12.90 |

### Position error, scale_0.44/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 410 | 2.99 | 2.91 | 4.27 | -2.97 | 32.9 | 1.18 | 0.74 | 2.86 |
| 10-20 m | 2967 | 6.44 | 6.33 | 9.84 | -5.54 | 41.7 | 2.69 | 1.41 | 5.09 |
| 20-40 m | 6678 | 13.63 | 12.64 | 21.11 | -11.32 | 45.9 | 3.01 | 1.57 | 7.41 |
| 40+ m | 3014 | 29.67 | 28.32 | 44.08 | -27.08 | 58.4 | 4.64 | 2.20 | 12.23 |

### Position error, barrel/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 1420 | 1.94 | 1.78 | 3.67 | -1.30 | 25.2 | 0.83 | 0.62 | 1.59 |
| 10-20 m | 3421 | 6.42 | 6.42 | 9.32 | -5.95 | 43.3 | 1.27 | 0.80 | 2.63 |
| 20-40 m | 6974 | 14.74 | 13.04 | 20.42 | -11.80 | 47.5 | 2.65 | 1.07 | 5.34 |
| 40+ m | 3592 | 27.81 | 26.50 | 41.36 | -26.18 | 52.2 | 4.30 | 2.02 | 10.23 |

### Position error, fps_half/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 627 | 2.78 | 3.04 | 4.20 | -2.72 | 36.4 | 0.83 | 0.56 | 2.17 |
| 10-20 m | 2909 | 6.69 | 6.80 | 9.47 | -6.52 | 45.0 | 1.21 | 0.74 | 2.67 |
| 20-40 m | 6731 | 13.82 | 13.37 | 20.30 | -12.89 | 47.7 | 2.14 | 1.29 | 4.22 |
| 40+ m | 3594 | 27.33 | 26.09 | 40.79 | -25.97 | 52.3 | 4.30 | 2.00 | 13.05 |

### Position error, motion_blur/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 724 | 2.47 | 2.67 | 3.82 | -2.29 | 32.1 | 0.83 | 0.45 | 2.05 |
| 10-20 m | 3056 | 6.34 | 6.42 | 8.87 | -6.21 | 41.4 | 1.11 | 0.70 | 2.50 |
| 20-40 m | 5449 | 13.46 | 12.03 | 19.11 | -10.76 | 43.9 | 2.23 | 0.89 | 4.03 |
| 40+ m | 1556 | 26.17 | 25.44 | 38.84 | -25.41 | 51.7 | 4.31 | 1.78 | 13.73 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0000/clean: too little paint on one of the lane lines
- 0000/h264_heavy: too little paint on one of the lane lines
- 0000/scale_0.67: too little paint on one of the lane lines
- 0000/scale_0.44: too little paint on one of the lane lines
- 0000/barrel: too little paint on one of the lane lines
- 0000/fps_half: too little paint on one of the lane lines
- 0000/motion_blur: too little paint on one of the lane lines
- 0003/clean: the lines don't meet near the middle of the picture (not this lane)
- 0003/h264_heavy: the lines don't meet near the middle of the picture (not this lane)
- 0003/scale_0.67: the lines don't meet near the middle of the picture (not this lane)
- 0003/scale_0.44: the lines don't meet near the middle of the picture (not this lane)
- 0003/barrel: the lines don't meet near the middle of the picture (not this lane)
- 0003/fps_half: the lines don't meet near the middle of the picture (not this lane)
- 0003/motion_blur: the lines don't meet near the middle of the picture (not this lane)
- 0004/clean: too little paint on one of the lane lines
- 0004/h264_heavy: too little paint on one of the lane lines
- 0004/scale_0.67: too little paint on one of the lane lines
- 0004/scale_0.44: too little paint on one of the lane lines
- 0004/barrel: too little paint on one of the lane lines
- 0004/fps_half: too little paint on one of the lane lines
- 0004/motion_blur: too little paint on one of the lane lines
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
| 0009 | realistic | 5.61 | 59.3 | recovered camera height 1.24 m (true 1.65 m); turns 182 degrees over the sequence |
| 0010 | realistic | 5.57 | 41.5 | – |
| 0008 | realistic | 5.26 | 39.8 | road texture/lines tracked on only 33% of steps; recovered camera height 1.17 m (true 1.65 m) |
| 0005 | realistic | 4.88 | 41.7 | – |
| 0001 | realistic | 3.86 | 55.1 | recovered camera height 1.04 m (true 1.65 m); turns 74 degrees over the sequence |
| 0020 | realistic | 3.58 | 45.8 | – |
| 0018 | realistic | 3.28 | 53.6 | recovered camera height 1.08 m (true 1.65 m) |
| 0020 | oracle | 2.26 | 29.0 | – |
| 0011 | realistic | 2.21 | 40.1 | – |
| 0010 | oracle | 2.06 | 8.2 | – |
| 0018 | oracle | 1.28 | 18.5 | – |
| 0008 | oracle | 1.28 | 6.1 | – |
| 0019 | realistic | 1.23 | 45.7 | – |
| 0004 | oracle | 1.16 | 7.8 | turns 75 degrees over the sequence |
| 0002 | realistic | 1.12 | 19.0 | camera car mostly stopped (median speed under 2 m/s) |
| 0014 | oracle | 1.05 | 9.9 | turns 91 degrees over the sequence |
| 0017 | oracle | 0.97 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0001 | oracle | 0.96 | 10.5 | turns 74 degrees over the sequence |
| 0006 | realistic | 0.95 | 50.2 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 1.18 m (true 1.65 m); turns 80 degrees over the sequence |
| 0005 | oracle | 0.93 | 6.2 | – |
| 0007 | oracle | 0.92 | 10.5 | turns 83 degrees over the sequence |
| 0013 | oracle | 0.91 | 12.3 | – |
| 0003 | oracle | 0.82 | 5.9 | – |
| 0009 | oracle | 0.77 | 7.3 | turns 182 degrees over the sequence |
| 0011 | oracle | 0.73 | 10.7 | – |
| 0019 | oracle | 0.72 | 27.8 | – |
| 0015 | oracle | 0.67 | 40.6 | camera car mostly stopped (median speed under 2 m/s) |
| 0000 | oracle | 0.56 | 11.4 | – |
| 0016 | oracle | 0.33 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0002 | oracle | 0.28 | 4.5 | camera car mostly stopped (median speed under 2 m/s) |
| 0006 | oracle | 0.23 | 5.4 | camera car mostly stopped (median speed under 2 m/s); turns 80 degrees over the sequence |
| 0016 | realistic | 0.04 | – | camera car mostly stopped (median speed under 2 m/s); recovered camera height 1.07 m (true 1.65 m) |
| 0012 | oracle | 0.01 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0017 | realistic | 0.00 | – | camera car mostly stopped (median speed under 2 m/s) |
