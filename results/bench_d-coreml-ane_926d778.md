# Benchmark: d-coreml-ane

- git `926d778` · 2026-11-23T09:48:08+00:00 · `python scripts/bench.py --label d-coreml-ane --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_COREML=ane`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_COREML': 'ane'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 4.7019 | 0.1623 | 0.2531 | 0.0001 | 1.8903 | 2.3338 | 0.0011 | 1740.1 | 2.5 % | correct |
| red-light | 4.8398 | 0.1605 | 0.2557 | 0.0001 | 1.9064 | 2.4564 | 0.001 | 1740.7 | 1.3 % | correct |
| rear-end | 4.8746 | 0.1575 | 0.2512 | 0.0001 | 1.8939 | 2.5214 | 0.0009 | 1764.7 | 3.4 % | correct |
| **all clips** | 14.416 | 0.4803 | 0.76 | 0.0003 | 5.6906 | 7.3116 | 0.003 | 1764.7 | | |
