# Benchmark: Lf-ego05

- git `fb9e31a` · 2026-11-23T10:34:41+00:00 · `python scripts/bench.py --label Lf-ego05 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.5`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1', 'CRASHLENS_VEC_PROJ': '1', 'CRASHLENS_EGO_SCALE': '0.5'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 4.9327 | 0.1843 | 0.3347 | 0.0001 | 2.7963 | 1.5655 | 0.001 | 1861.0 | 2.5 % | correct |
| red-light | 5.0559 | 0.1847 | 0.3438 | 0.0001 | 2.8038 | 1.6491 | 0.001 | 1861.1 | 1.2 % | correct |
| rear-end | 5.1424 | 0.1839 | 0.3363 | 0.0001 | 2.8253 | 1.7419 | 0.0009 | 1863.0 | 3.3 % | correct |
| **all clips** | 15.131 | 0.5529 | 1.0148 | 0.0003 | 8.4254 | 4.9565 | 0.0029 | 1863.0 | | |
