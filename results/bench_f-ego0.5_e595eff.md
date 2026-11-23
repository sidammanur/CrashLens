# Benchmark: f-ego0.5

- git `e595eff` · 2026-11-23T10:02:12+00:00 · `python scripts/bench.py --label f-ego0.5 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_EGO_SCALE=0.5`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1', 'CRASHLENS_EGO_SCALE': '0.5'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 4.0675 | 0.1628 | 0.2572 | 0.0001 | 2.1751 | 1.3907 | 0.0011 | 1861.3 | 2.5 % | correct |
| red-light | 4.1972 | 0.1707 | 0.2651 | 0.0001 | 2.1746 | 1.5227 | 0.001 | 1863.1 | 1.2 % | correct |
| rear-end | 4.3929 | 0.1753 | 0.2726 | 0.0001 | 2.2026 | 1.6762 | 0.001 | 1856.3 | 3.3 % | correct |
| **all clips** | 12.658 | 0.5088 | 0.7949 | 0.0003 | 6.5523 | 4.5896 | 0.0031 | 1863.1 | | |
