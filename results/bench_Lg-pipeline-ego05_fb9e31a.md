# Benchmark: Lg-pipeline-ego05

- git `fb9e31a` · 2026-11-23T10:40:10+00:00 · `python scripts/bench.py --label Lg-pipeline-ego05 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.5 CRASHLENS_PIPELINE=1`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1', 'CRASHLENS_VEC_PROJ': '1', 'CRASHLENS_EGO_SCALE': '0.5', 'CRASHLENS_PIPELINE': '1'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 4.686 | 0.1827 | 2.4368 | 0.0001 | 2.9149 | 1.5325 | 0.0011 | 1866.7 | 2.5 % | correct |
| red-light | 4.837 | 0.1773 | 2.4388 | 0.0001 | 2.9438 | 1.6547 | 0.001 | 1865.9 | 1.2 % | correct |
| rear-end | 4.9323 | 0.1801 | 2.4739 | 0.0001 | 2.9405 | 1.7367 | 0.0009 | 1867.7 | 3.3 % | correct |
| **all clips** | 14.455 | 0.5401 | 7.3495 | 0.0003 | 8.7992 | 4.9239 | 0.003 | 1867.7 | | |
