# Benchmark: a-memframes

- git `a8c7ab3` · 2026-11-23T09:11:42+00:00 · `python scripts/bench.py --label a-memframes --runs 5 CRASHLENS_FRAMES=memory`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, Battery Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 6.8047 | 0.1642 | 0.2549 | 0.0001 | 3.9748 | 2.3497 | 0.0011 | 1590.3 | 2.5 % | correct |
| red-light | 7.1702 | 0.1687 | 0.2579 | 0.0001 | 4.0778 | 2.558 | 0.001 | 1865.8 | 1.2 % | correct |
| rear-end | 7.1341 | 0.1685 | 0.2566 | 0.0001 | 4.083 | 2.5696 | 0.0009 | 1864.3 | 3.3 % | correct |
| **all clips** | 21.109 | 0.5014 | 0.7694 | 0.0003 | 12.1356 | 7.4773 | 0.003 | 1865.8 | | |
