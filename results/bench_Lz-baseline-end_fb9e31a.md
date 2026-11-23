# Benchmark: Lz-baseline-end

- git `fb9e31a` · 2026-11-23T10:41:46+00:00 · `python scripts/bench.py --label Lz-baseline-end --runs 5`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: none · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 8.8368 | 0.1902 | 0.3387 | 0.0001 | 5.5383 | 2.7086 | 0.0011 | 1579.4 | 2.5 % | correct |
| red-light | 8.9122 | 0.1842 | 0.341 | 0.0001 | 5.6367 | 2.6881 | 0.001 | 1580.6 | 1.2 % | correct |
| rear-end | 8.8 | 0.1853 | 0.3344 | 0.0001 | 5.5206 | 2.7072 | 0.0009 | 1577.7 | 3.2 % | correct |
| **all clips** | 26.549 | 0.5597 | 1.0141 | 0.0003 | 16.6956 | 8.1039 | 0.003 | 1580.6 | | |
