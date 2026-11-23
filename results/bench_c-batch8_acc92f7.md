# Benchmark: c-batch8

- git `acc92f7` · 2026-11-23T09:35:57+00:00 · `python scripts/bench.py --label c-batch8 --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=8`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_YOLO_BATCH': '8'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.2615 | 0.1672 | 0.26 | 0.0001 | 2.4052 | 2.3615 | 0.0011 | 1947.8 | 2.5 % | correct |
| red-light | 5.3614 | 0.1676 | 0.2607 | 0.0001 | 2.3555 | 2.523 | 0.0011 | 1947.3 | 1.2 % | correct |
| rear-end | 7.0946 | 0.188 | 0.3099 | 0.0001 | 2.7192 | 2.5741 | 0.0009 | 1631.8 | 3.3 % | correct |
| **all clips** | 17.718 | 0.5228 | 0.8306 | 0.0003 | 7.4799 | 7.4586 | 0.0031 | 1947.8 | | |
