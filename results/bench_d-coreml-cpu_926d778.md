# Benchmark: d-coreml-cpu

- git `926d778` · 2026-11-23T09:49:49+00:00 · `python scripts/bench.py --label d-coreml-cpu --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_COREML=cpu`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_COREML': 'cpu'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.9605 | 0.1618 | 0.2521 | 0.0001 | 3.1806 | 2.2939 | 0.0011 | 1777.3 | 2.5 % | correct |
| red-light | 6.1381 | 0.1633 | 0.2569 | 0.0001 | 3.1712 | 2.4668 | 0.001 | 1778.1 | 1.3 % | correct |
| rear-end | 6.1827 | 0.163 | 0.2516 | 0.0001 | 3.1483 | 2.5592 | 0.0009 | 1778.2 | 3.3 % | correct |
| **all clips** | 18.281 | 0.4881 | 0.7606 | 0.0003 | 9.5001 | 7.3199 | 0.003 | 1778.2 | | |
