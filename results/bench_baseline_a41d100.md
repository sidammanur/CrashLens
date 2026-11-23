# Benchmark: baseline

- git `a41d100` · 2026-11-23T09:04:47+00:00 · `python scripts/bench.py --label baseline --runs 5`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, Battery Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: none · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 7.1981 | 0.1621 | 0.2467 | 0.0001 | 4.2745 | 2.4525 | 0.0011 | 1430.1 | 2.5 % | correct |
| red-light | 7.2135 | 0.1683 | 0.2533 | 0.0001 | 4.2554 | 2.4778 | 0.001 | 1583.1 | 1.2 % | correct |
| rear-end | 7.1408 | 0.1677 | 0.249 | 0.0001 | 4.1964 | 2.485 | 0.0009 | 1549.1 | 3.2 % | correct |
| **all clips** | 21.552 | 0.4981 | 0.749 | 0.0003 | 12.7263 | 7.4153 | 0.003 | 1583.1 | | |
