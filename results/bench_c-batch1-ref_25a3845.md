# Benchmark: c-batch1-ref

- git `25a3845` · 2026-11-23T09:58:01+00:00 · `python scripts/bench.py --label c-batch1-ref --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.185 | 0.1748 | 0.2652 | 0.0001 | 2.1957 | 2.4716 | 0.0011 | 1865.6 | 2.5 % | correct |
| red-light | 5.2734 | 0.1709 | 0.2672 | 0.0001 | 2.1763 | 2.5976 | 0.001 | 1866.9 | 1.2 % | correct |
| rear-end | 5.3541 | 0.1647 | 0.2539 | 0.0001 | 2.3257 | 2.5773 | 0.0009 | 1868.1 | 3.3 % | correct |
| **all clips** | 15.812 | 0.5104 | 0.7863 | 0.0003 | 6.6977 | 7.6465 | 0.003 | 1868.1 | | |
