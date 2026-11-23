# Benchmark: Ld-coreml-ane

- git `fb9e31a` · 2026-11-23T10:31:04+00:00 · `python scripts/bench.py --label Ld-coreml-ane --runs 5 CRASHLENS_FRAMES=memory CRASHLENS_COREML=ane`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit · Python 3.11.18 · torch 2.15.0 · OpenCV 4.11.0
- flags: {'CRASHLENS_FRAMES': 'memory', 'CRASHLENS_COREML': 'ane'} · median of 5 runs per clip after 1 discarded warm-up

| Clip | Total (s) | ingest | extract_frames | crop_excerpt | detect_track | reconstruct | facts | Peak RSS (MB) | Own-speed median error | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| left-turn | 5.0374 | 0.1832 | 0.3261 | 0.0001 | 1.9613 | 2.5071 | 0.0011 | 1740.2 | 2.5 % | correct |
| red-light | 5.1414 | 0.1787 | 0.3272 | 0.0001 | 1.9562 | 2.6225 | 0.001 | 1739.6 | 1.3 % | correct |
| rear-end | 5.1178 | 0.1709 | 0.314 | 0.0001 | 1.913 | 2.6532 | 0.0009 | 1739.2 | 3.4 % | correct |
| **all clips** | 15.297 | 0.5328 | 0.9673 | 0.0003 | 5.8305 | 7.7828 | 0.003 | 1740.2 | | |
