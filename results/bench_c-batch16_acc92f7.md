# Benchmark: c-batch16

- git `acc92f7` · 2026-11-23T09:38:31+00:00 · `python scripts/bench.py --label c-batch16 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=16`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '16'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.2968 | 0.1698 | 0.2581 | 0.0001 | 2.4162 | 2.4216 | 0.0011 | 1716.4 | 2.5 % | correct |
| red-light | 5.3154 | 0.1585 | 0.2525 | 0.0001 | 2.3723 | 2.4672 | 0.001 | 1994.0 | 1.2 % | correct |
| rear-end | 5.465 | 0.1598 | 0.2524 | 0.0001 | 2.4311 | 2.5367 | 0.0009 | 1888.5 | 3.3 % | correct |
| **all clips** | 16.077 | 0.4881 | 0.763 | 0.0003 | 7.2196 | 7.4255 | 0.003 | 1994.0 | | |
