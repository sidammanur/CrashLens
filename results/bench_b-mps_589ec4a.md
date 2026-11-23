# Benchmark: b-mps

- git `589ec4a` · 2026-11-23T09:15:24+00:00 · `python scripts/bench.py --label b-mps --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_DEVICE=mps`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, Battery Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_DEVICE': 'mps'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 6.9012 | 0.1634 | 0.2532 | 0.0001 | 4.0604 | 2.3677 | 0.0011 | 1863.9 | 2.5 % | correct |
| red-light | 6.9426 | 0.1665 | 0.2551 | 0.0001 | 3.9967 | 2.4748 | 0.001 | 1866.6 | 1.2 % | correct |
| rear-end | 6.9474 | 0.1642 | 0.2533 | 0.0001 | 3.9511 | 2.5215 | 0.0009 | 1863.8 | 3.3 % | correct |
| **all clips** | 20.791 | 0.4941 | 0.7616 | 0.0003 | 12.0082 | 7.364 | 0.003 | 1866.6 | | |
