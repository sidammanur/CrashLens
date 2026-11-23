# Benchmark: b-cpu

- git `589ec4a` · 2026-11-23T09:17:40+00:00 · `python scripts/bench.py --label b-cpu --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_DEVICE=cpu`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, Battery Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_DEVICE': 'cpu'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 18.7063 | 0.175 | 0.2691 | 0.0001 | 15.6279 | 2.5468 | 0.0011 | 1806.2 | 2.5 % | correct |
| red-light | 18.5217 | 0.1739 | 0.2708 | 0.0001 | 15.3881 | 2.6271 | 0.0011 | 1951.9 | 1.2 % | correct |
| rear-end | 19.0469 | 0.1735 | 0.2733 | 0.0001 | 15.6602 | 2.7806 | 0.0009 | 1841.3 | 3.3 % | correct |
| **all clips** | 56.275 | 0.5224 | 0.8132 | 0.0003 | 46.6762 | 7.9545 | 0.0031 | 1951.9 | | |
