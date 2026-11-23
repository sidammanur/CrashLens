# Benchmark: c-batch1

- git `acc92f7` · 2026-11-23T09:31:34+00:00 · `python scripts/bench.py --label c-batch1 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '1'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 4.9758 | 0.163 | 0.2546 | 0.0001 | 2.1636 | 2.3434 | 0.001 | 1769.6 | 2.5 % | correct |
| red-light | 5.165 | 0.1666 | 0.2568 | 0.0001 | 2.1885 | 2.4987 | 0.001 | 1852.7 | 1.2 % | correct |
| rear-end | 5.5841 | 0.1655 | 0.2508 | 0.0001 | 2.18 | 2.5551 | 0.0009 | 1862.8 | 3.3 % | correct |
| **all clips** | 15.725 | 0.4951 | 0.7622 | 0.0003 | 6.5321 | 7.3972 | 0.0029 | 1862.8 | | |
