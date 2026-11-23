# Interleaved benchmark (5 rounds)

- git `2bd567b` · 2026-11-23T10:48:45+00:00 · `python scripts/bench.py --runs 5 --round-robin baseline= a-memframes=CRASHLENS_FRAMES=memory c-single-pass=CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 d-coreml-ane=CRASHLENS_FRAMES=memory CRASHLENS_COREML=ane e-vecproj=CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 f-ego05=CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.5 g-pipeline=CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_PIPELINE=1 all-but-d=CRASHLENS_FRAMES=memory CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.5 CRASHLENS_PIPELINE=1`
- machine: Apple M5 (4P+6E CPU, 10-core GPU, 24.0 GB, AC Power) · macOS-26.6.2-arm64-arm-64bit
- each round runs every config once per clip (fresh process: 1 warm-up + 1 timed run); totals are the sum over the 3 clips; speedup = median over rounds of baseline/config within a round

| Config | Median total (s) | Speedup vs baseline (median, range) | detect_track | reconstruct | extract_frames | Peak RSS (MB) | Own-speed error | Verdicts |
|---|---|---|---|---|---|---|---|---|
| baseline | 26.5453 | 1.0× (1.0–1.0) | 16.3867 | 7.8269 | 0.821 | 1555.2 | 2.5 % / 1.2 % / 3.2 % | all correct |
| a-memframes | 32.6071 | 1.021× (0.519–1.781) | 13.0201 | 18.014 | 0.7659 | 1869.8 | 2.5 % / 1.2 % / 3.3 % | all correct |
| c-single-pass | 15.6562 | 1.442× (1.074–2.238) | 6.9464 | 7.6415 | 0.7839 | 1867.8 | 2.5 % / 1.2 % / 3.3 % | all correct |
| d-coreml-ane | 14.4768 | 1.834× (1.446–2.635) | 5.6732 | 7.3249 | 0.7583 | 1741.0 | 2.5 % / 1.3 % / 3.4 % | all correct |
| e-vecproj | 15.8147 | 1.536× (1.348–2.393) | 6.8668 | 7.5112 | 0.7689 | 1866.0 | 2.5 % / 1.2 % / 3.3 % | all correct |
| f-ego05 | 15.1476 | 1.752× (1.149–2.713) | 6.9673 | 4.886 | 0.7718 | 1863.8 | 2.5 % / 1.2 % / 3.3 % | all correct |
| g-pipeline | 15.4788 | 1.54× (1.227–2.445) | 7.3853 | 7.5368 | 6.14 | 1880.1 | 2.5 % / 1.2 % / 3.3 % | all correct |
| all-but-d | 14.5726 | 1.822× (0.901–2.692) | 8.9672 | 5.5304 | 7.1652 | 1877.7 | 2.5 % / 1.2 % / 3.3 % | all correct |
