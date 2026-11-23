# Benchmark: c-batch4

- git `acc92f7` · 2026-11-23T09:33:36+00:00 · `python scripts/bench.py --label c-batch4 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=4`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '4'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.2119 | 0.1668 | 0.2571 | 0.0001 | 2.3794 | 2.3372 | 0.001 | 1925.2 | 2.5 % | correct |
| red-light | 5.5569 | 0.1666 | 0.26 | 0.0001 | 2.364 | 2.7092 | 0.001 | 1928.2 | 1.2 % | correct |
| rear-end | 5.3836 | 0.1566 | 0.2492 | 0.0001 | 2.3603 | 2.5327 | 0.0009 | 1923.7 | 3.3 % | correct |
| **all clips** | 16.152 | 0.49 | 0.7663 | 0.0003 | 7.1037 | 7.5791 | 0.0029 | 1928.2 | | |
