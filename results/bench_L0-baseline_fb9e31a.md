# Benchmark: L0-baseline

- git `fb9e31a` · 2026-11-23T10:14:03+00:00 · `python scripts/bench.py --label L0-baseline --runs 5`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: none · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 7.1183 | 0.167 | 0.2477 | 0.0001 | 4.218 | 2.4376 | 0.001 | 1580.2 | 2.5 % | correct |
| red-light | 7.2866 | 0.1683 | 0.257 | 0.0001 | 4.1706 | 2.5858 | 0.001 | 1580.3 | 1.2 % | correct |
| rear-end | 7.3344 | 0.1659 | 0.2447 | 0.0001 | 4.4327 | 2.4515 | 0.0009 | 1577.7 | 3.2 % | correct |
| **all clips** | 21.739 | 0.5012 | 0.7494 | 0.0003 | 12.8213 | 7.4749 | 0.0029 | 1580.3 | | |
