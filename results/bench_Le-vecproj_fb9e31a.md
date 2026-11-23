# Benchmark: Le-vecproj

- git `fb9e31a` · 2026-11-23T10:32:45+00:00 · `python scripts/bench.py --label Le-vecproj --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1', 'CRASHLENS_VEC_PROJ': '1'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.7706 | 0.182 | 0.3197 | 0.0001 | 2.708 | 2.4879 | 0.001 | 1863.5 | 2.5 % | correct |
| red-light | 6.0205 | 0.1802 | 0.3328 | 0.0001 | 2.7414 | 2.6622 | 0.001 | 1866.3 | 1.2 % | correct |
| rear-end | 6.0659 | 0.1807 | 0.3259 | 0.0001 | 2.7735 | 2.7316 | 0.0009 | 1863.3 | 3.3 % | correct |
| **all clips** | 17.857 | 0.5429 | 0.9784 | 0.0003 | 8.2229 | 7.8817 | 0.0029 | 1866.3 | | |
