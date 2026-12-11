# Real-world measurement accuracy: kitti_tune_from_0d32a01

Commit `dd4c89b` · 2026-12-11T08:28:35+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset kitti --split tune --resummarize data/eval_real/kitti_0d32a01/pairs.json` · 0 s

Sequences (10): 0000, 0001, 0002, 0003, 0004, 0005, 0009, 0011, 0017, 0020

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 9 | 1.14 | 11.2 | 3.18 | 0.689 (n=6095) | – |
| clean/realistic | 6 | 3.77 | 50.0 | 3.07 | 0.648 (n=5722) | – |
| h264_heavy/realistic | 6 | 4.57 | 56.9 | 3.51 | 0.684 (n=5458) | – |
| scale_0.67/realistic | 6 | 3.56 | 46.6 | 3.26 | 0.521 (n=5768) | – |
| scale_0.44/realistic | 6 | 4.08 | 52.9 | 3.54 | 0.327 (n=5652) | – |
| barrel/realistic | 6 | 3.95 | 52.0 | 3.14 | 0.699 (n=6453) | – |
| fps_half/realistic | 6 | 4.06 | 48.6 | 2.95 | 0.616 (n=5596) | – |
| motion_blur/realistic | 6 | 3.81 | 49.5 | 3.03 | 0.729 (n=5170) | – |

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
| 0-10 m | 366 | 3.00 | 3.19 | 4.27 | -2.96 | 37.0 | 0.75 | 0.61 | 1.89 |
| 10-20 m | 2219 | 6.80 | 6.99 | 9.50 | -6.80 | 46.0 | 1.21 | 0.84 | 2.41 |
| 20-40 m | 4922 | 14.01 | 13.62 | 20.19 | -12.87 | 49.4 | 2.35 | 1.51 | 4.38 |
| 40+ m | 2923 | 28.70 | 27.28 | 41.96 | -27.09 | 52.3 | 4.79 | 2.59 | 13.34 |

### Position error, h264_heavy/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 436 | 2.66 | 2.67 | 4.12 | -2.52 | 32.3 | 0.88 | 0.59 | 2.17 |
| 10-20 m | 2188 | 6.68 | 6.74 | 9.49 | -6.68 | 42.9 | 1.14 | 0.92 | 2.12 |
| 20-40 m | 4346 | 13.14 | 13.28 | 18.94 | -12.66 | 46.5 | 1.95 | 1.34 | 3.93 |
| 40+ m | 2210 | 28.08 | 25.57 | 42.86 | -22.12 | 50.1 | 4.01 | 2.11 | 9.69 |

### Position error, scale_0.67/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 336 | 2.76 | 2.74 | 3.83 | -2.75 | 31.2 | 0.88 | 0.64 | 2.04 |
| 10-20 m | 2286 | 5.93 | 5.62 | 9.06 | -5.91 | 35.6 | 1.36 | 1.06 | 2.77 |
| 20-40 m | 4860 | 11.51 | 10.13 | 19.48 | -9.49 | 38.3 | 2.77 | 1.51 | 5.89 |
| 40+ m | 2767 | 24.86 | 24.66 | 42.86 | -22.30 | 51.1 | 5.33 | 2.50 | 13.66 |

### Position error, scale_0.44/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 255 | 2.79 | 2.74 | 4.01 | -2.79 | 30.7 | 1.49 | 1.33 | 3.08 |
| 10-20 m | 2216 | 5.92 | 5.67 | 9.67 | -5.62 | 38.2 | 3.00 | 1.89 | 6.35 |
| 20-40 m | 4704 | 12.76 | 12.58 | 20.52 | -11.22 | 46.0 | 3.69 | 2.04 | 8.92 |
| 40+ m | 2414 | 29.71 | 28.10 | 44.40 | -26.85 | 57.9 | 5.10 | 2.47 | 13.14 |

### Position error, barrel/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 959 | 1.96 | 1.76 | 3.77 | -1.38 | 23.9 | 0.77 | 0.62 | 1.55 |
| 10-20 m | 2599 | 6.24 | 6.27 | 9.25 | -6.16 | 43.5 | 1.31 | 1.01 | 2.69 |
| 20-40 m | 4821 | 13.97 | 13.23 | 19.89 | -12.24 | 48.3 | 2.54 | 1.38 | 6.19 |
| 40+ m | 2905 | 27.25 | 26.00 | 40.23 | -25.89 | 50.4 | 4.54 | 2.13 | 12.49 |

### Position error, fps_half/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 378 | 2.94 | 3.10 | 4.28 | -2.91 | 35.4 | 0.86 | 0.66 | 2.34 |
| 10-20 m | 2149 | 6.64 | 6.83 | 9.49 | -6.64 | 45.5 | 1.35 | 1.01 | 2.75 |
| 20-40 m | 4693 | 13.69 | 13.74 | 20.10 | -12.90 | 48.3 | 2.41 | 1.61 | 4.83 |
| 40+ m | 2949 | 27.10 | 25.86 | 40.16 | -25.80 | 51.1 | 4.71 | 2.23 | 13.73 |

### Position error, motion_blur/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 429 | 2.50 | 2.58 | 3.70 | -2.40 | 29.5 | 0.92 | 0.44 | 2.18 |
| 10-20 m | 2310 | 6.31 | 6.43 | 8.88 | -6.31 | 40.4 | 1.25 | 0.91 | 2.69 |
| 20-40 m | 3969 | 12.85 | 12.25 | 18.71 | -11.81 | 44.7 | 2.25 | 1.12 | 4.32 |
| 40+ m | 1284 | 26.20 | 25.36 | 37.93 | -25.28 | 51.5 | 4.82 | 1.87 | 14.76 |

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

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 0009 | realistic | 5.61 | 59.3 | recovered camera height 1.24 m (true 1.65 m); turns 182 degrees over the sequence |
| 0005 | realistic | 4.88 | 41.7 | – |
| 0001 | realistic | 3.86 | 55.1 | recovered camera height 1.04 m (true 1.65 m); turns 74 degrees over the sequence |
| 0020 | realistic | 3.58 | 45.8 | – |
| 0020 | oracle | 2.26 | 29.0 | – |
| 0011 | realistic | 2.21 | 40.1 | – |
| 0004 | oracle | 1.16 | 7.8 | turns 75 degrees over the sequence |
| 0002 | realistic | 1.12 | 19.0 | camera car mostly stopped (median speed under 2 m/s) |
| 0017 | oracle | 0.97 | – | camera car mostly stopped (median speed under 2 m/s) |
| 0001 | oracle | 0.96 | 10.5 | turns 74 degrees over the sequence |
| 0005 | oracle | 0.93 | 6.2 | – |
| 0003 | oracle | 0.82 | 5.9 | – |
| 0009 | oracle | 0.77 | 7.3 | turns 182 degrees over the sequence |
| 0011 | oracle | 0.73 | 10.7 | – |
| 0000 | oracle | 0.56 | 11.4 | – |
| 0002 | oracle | 0.28 | 4.5 | camera car mostly stopped (median speed under 2 m/s) |
| 0017 | realistic | 0.00 | – | camera car mostly stopped (median speed under 2 m/s) |
