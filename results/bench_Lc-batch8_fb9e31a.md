# Benchmark: Lc-batch8

- git `fb9e31a` · 2026-11-23T10:29:00+00:00 · `python scripts/bench.py --label Lc-batch8 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=8`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '8'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 6.2047 | 0.1927 | 0.3453 | 0.0001 | 3.0377 | 2.5696 | 0.0011 | 1768.5 | 2.5 % | correct |
| red-light | 6.3548 | 0.1894 | 0.3515 | 0.0001 | 3.0296 | 2.7278 | 0.001 | 1945.8 | 1.2 % | correct |
| rear-end | 6.3976 | 0.1881 | 0.3425 | 0.0001 | 3.0268 | 2.7728 | 0.0009 | 1947.3 | 3.3 % | correct |
| **all clips** | 18.957 | 0.5702 | 1.0393 | 0.0003 | 9.0941 | 8.0702 | 0.003 | 1947.3 | | |
