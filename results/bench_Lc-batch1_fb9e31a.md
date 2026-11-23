# Benchmark: Lc-batch1

- git `fb9e31a` · 2026-11-23T10:26:59+00:00 · `python scripts/bench.py --label Lc-batch1 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.9433 | 0.2 | 0.3386 | 0.0001 | 2.8208 | 2.5562 | 0.0011 | 1865.0 | 2.5 % | correct |
| red-light | 6.2238 | 0.1893 | 0.3432 | 0.0001 | 2.8343 | 2.7302 | 0.001 | 1864.5 | 1.2 % | correct |
| rear-end | 6.1901 | 0.1846 | 0.3382 | 0.0001 | 2.8424 | 2.7686 | 0.0009 | 1862.1 | 3.3 % | correct |
| **all clips** | 18.357 | 0.5739 | 1.02 | 0.0003 | 8.4975 | 8.055 | 0.003 | 1865.0 | | |
