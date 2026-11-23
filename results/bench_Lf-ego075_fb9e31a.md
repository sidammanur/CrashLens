# Benchmark: Lf-ego075

- git `fb9e31a` · 2026-11-23T10:36:22+00:00 · `python scripts/bench.py --label Lf-ego075 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.75`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1', 'CRASHLENS_VEC_PROJ': '1', 'CRASHLENS_EGO_SCALE': '0.75'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.7984 | 0.1847 | 0.3392 | 0.0001 | 2.7887 | 2.4278 | 0.0011 | 1870.3 | 2.5 % | correct |
| red-light | 5.9113 | 0.1793 | 0.341 | 0.0001 | 2.7804 | 2.5504 | 0.001 | 1872.6 | 1.2 % | correct |
| rear-end | 6.0049 | 0.1789 | 0.3283 | 0.0001 | 2.7693 | 2.6727 | 0.0009 | 1867.6 | 3.3 % | correct |
| **all clips** | 17.715 | 0.5429 | 1.0085 | 0.0003 | 8.3384 | 7.6509 | 0.003 | 1872.6 | | |
