# Benchmark: e-vecproj

- git `25a3845` · 2026-11-23T09:56:09+00:00 · `python scripts/bench.py --label e-vecproj --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1', 'CRASHLENS_VEC_PROJ': '1'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 4.9761 | 0.1621 | 0.2518 | 0.0001 | 2.1693 | 2.337 | 0.0011 | 1865.6 | 2.5 % | correct |
| red-light | 5.0942 | 0.1617 | 0.2547 | 0.0001 | 2.1711 | 2.4545 | 0.001 | 1869.2 | 1.2 % | correct |
| rear-end | 5.2209 | 0.1658 | 0.2555 | 0.0001 | 2.1732 | 2.5721 | 0.0009 | 1862.7 | 3.3 % | correct |
| **all clips** | 15.291 | 0.4896 | 0.762 | 0.0003 | 6.5136 | 7.3636 | 0.003 | 1869.2 | | |
