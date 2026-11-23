# Benchmark: La-memframes

- git `fb9e31a` · 2026-11-23T10:16:56+00:00 · `python scripts/bench.py --label La-memframes --runs 5 CRASHLENS_FRAMES=memory`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 7.0943 | 0.1733 | 0.2603 | 0.0001 | 4.137 | 2.4559 | 0.0011 | 1864.8 | 2.5 % | correct |
| red-light | 7.4446 | 0.1671 | 0.2605 | 0.0001 | 4.4709 | 2.4899 | 0.001 | 1867.0 | 1.2 % | correct |
| rear-end | 7.8487 | 0.1622 | 0.2896 | 0.0001 | 4.7444 | 2.6079 | 0.0009 | 1864.3 | 3.3 % | correct |
| **all clips** | 22.388 | 0.5026 | 0.8104 | 0.0003 | 13.3523 | 7.5537 | 0.003 | 1867.0 | | |
