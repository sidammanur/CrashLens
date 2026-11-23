# Benchmark: Lg-pipeline

- git `fb9e31a` · 2026-11-23T10:38:18+00:00 · `python scripts/bench.py --label Lg-pipeline --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_PIPELINE=1`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1', 'CRASHLENS_VEC_PROJ': '1', 'CRASHLENS_PIPELINE': '1'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.6428 | 0.1836 | 2.4274 | 0.0001 | 2.9012 | 2.5038 | 0.001 | 1873.6 | 2.5 % | correct |
| red-light | 5.79 | 0.1785 | 2.4081 | 0.0001 | 2.9037 | 2.6419 | 0.001 | 1873.1 | 1.2 % | correct |
| rear-end | 5.8487 | 0.1764 | 2.4387 | 0.0001 | 2.8979 | 2.7191 | 0.0009 | 1869.5 | 3.3 % | correct |
| **all clips** | 17.282 | 0.5385 | 7.2742 | 0.0003 | 8.7028 | 7.8648 | 0.0029 | 1873.6 | | |
