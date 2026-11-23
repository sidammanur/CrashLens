# Benchmark: f-ego0.75

- git `e595eff` · 2026-11-23T10:03:37+00:00 · `python scripts/bench.py --label f-ego0.75 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_EGO_SCALE=0.75`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1', 'CRASHLENS_EGO_SCALE': '0.75'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.1524 | 0.168 | 0.264 | 0.0001 | 2.3986 | 2.3269 | 0.0011 | 1875.1 | 2.5 % | correct |
| red-light | 5.1773 | 0.1705 | 0.265 | 0.0001 | 2.2908 | 2.3937 | 0.001 | 1872.5 | 1.2 % | correct |
| rear-end | 7.5484 | 0.1689 | 0.2782 | 0.0001 | 2.5054 | 2.6138 | 0.0009 | 1868.0 | 3.3 % | correct |
| **all clips** | 17.878 | 0.5074 | 0.8072 | 0.0003 | 7.1948 | 7.3344 | 0.003 | 1875.1 | | |
