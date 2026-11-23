# Benchmark: f-ego0.75

- git `e595eff` · 2026-11-23T10:09:20+00:00 · `python scripts/bench.py --label f-ego0.75 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_EGO_SCALE=0.75`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1', 'CRASHLENS_EGO_SCALE': '0.75'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.5967 | 0.1694 | 0.31 | 0.0001 | 2.6706 | 2.3797 | 0.0011 | 1871.2 | 2.5 % | correct |
| red-light | 5.7729 | 0.1783 | 0.3265 | 0.0001 | 2.7235 | 2.4843 | 0.001 | 1870.5 | 1.2 % | correct |
| rear-end | 6.0868 | 0.1869 | 0.3339 | 0.0001 | 2.8094 | 2.6989 | 0.0009 | 1874.4 | 3.3 % | correct |
| **all clips** | 17.456 | 0.5346 | 0.9704 | 0.0003 | 8.2035 | 7.5629 | 0.003 | 1874.4 | | |
