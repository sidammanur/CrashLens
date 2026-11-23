# Benchmark: Lb-cpu

- git `fb9e31a` · 2026-11-23T10:20:06+00:00 · `python scripts/bench.py --label Lb-cpu --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_DEVICE=cpu`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_DEVICE': 'cpu'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 22.2575 | 0.175 | 0.3152 | 0.0001 | 19.2005 | 2.5111 | 0.0011 | 1922.4 | 2.5 % | correct |
| red-light | 23.1411 | 0.1853 | 0.3445 | 0.0001 | 19.8645 | 2.6764 | 0.001 | 1963.6 | 1.2 % | correct |
| rear-end | 22.4939 | 0.1771 | 0.3198 | 0.0001 | 19.2423 | 2.6837 | 0.0009 | 1971.9 | 3.3 % | correct |
| **all clips** | 67.892 | 0.5374 | 0.9795 | 0.0003 | 58.3073 | 7.8712 | 0.003 | 1971.9 | | |
