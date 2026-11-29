# Stall diagnosis

- git `860ef74` · 2026-11-28T08:23:32+00:00 · `python scripts/diagnose_stall.py --summarize /var/folders/k_/nyqp7d85139bwjm2b99ysnqh0000gn/T/tmp.mlinzodTz0/stall_raw.json --procs /var/folders/k_/nyqp7d85139bwjm2b99ysnqh0000gn/T/tmp.mlinzodTz0/stall_raw.procs.json --note power: Battery Power --note py-spy: ../results/stall_860ef74.speedscope.json`
- machine: Apple M5 (4P+6E CPU, 24.0 GB, Battery Power) · macOS-26.6.2-arm64-arm-64bit
- note: power: Battery Power
- note: py-spy: ../results/stall_860ef74.speedscope.json

## stall_raw.json: 40 runs in one process

`scripts/diagnose_stall.py --runs 40 --pause 3 --out /var/folders/k_/nyqp7d85139bwjm2b99ysnqh0000gn/T/tmp.mlinzodTz0/stall_raw`

- total per run: 7.13–9.17 s (median 7.24)
- reconstruct per run: 2.49–2.61 s (median 2.53; first 2.51, last 2.61)
- **stalls (run > 2x the median of its clip (left-turn 7.28 s, rear-end 7.21 s, red-light 7.22 s)): 0 of 40**
- GC: 2439 pauses, longest 0.0636 s, total 0.562 s
- sampler: 22896 samples at 10 ms; largest gaps [0.102, 0.076, 0.072, 0.069, 0.065] s; process CPU / wall 0.73; major page faults after run 0: 0

| Slowest single call | max (s) | calls | total (s) |
|---|---|---|---|
| `R.ego_from_video` | 2.5795 | 40 | 100.23 |
| `R.line_scan_speeds` | 0.4484 | 40 | 16.89 |
| `R.ego_step` | 0.1228 | 1120 | 19.49 |
| `cv2.findTransformECC` | 0.1204 | 762 | 17.68 |
| `R.ego_window_features` | 0.0734 | 1400 | 55.91 |
| `R.integrate_ego` | 0.012 | 40 | 0.34 |
| `cv2.goodFeaturesToTrack` | 0.0076 | 1400 | 5.7 |
| `cv2.calcOpticalFlowPyrLK` | 0.0063 | 16560 | 27.2 |
| `R.kalman_smooth` | 0.0022 | 120 | 0.11 |
| `cv2.imread` | 0.0021 | 2349 | 2.65 |
| `cv2.resize` | 0.0015 | 5480 | 2.17 |
| `R.measure_other` | 0.0015 | 80 | 0.07 |

Slowest reconstruction (run 39, left-turn, 2.61 s), most frequent main-thread leaf stacks:

- 209 × `ops.py:240:non_max_suppression < predict.py:55:postprocess < predictor.py:336:stream_inference`
- 45 × `reconstruct.py:463:<listcomp> < reconstruct.py:463:ego_window_features < diagnose_stall.py:72:w`
- 37 × `diagnose_stall.py:72:w < reconstruct.py:472:ego_window_features < diagnose_stall.py:72:w`
- 33 × `conv.py:560:_conv_forward < conv.py:565:forward < module.py:1798:_call_impl`
- 31 × `diagnose_stall.py:72:w < reconstruct.py:374:ego_step < diagnose_stall.py:72:w`
- 29 × `diagnose_stall.py:72:w < reconstruct.py:473:ego_window_features < diagnose_stall.py:72:w`
- 17 × `patches.py:38:imread < loaders.py:425:__next__ < predictor.py:319:stream_inference`
- 16 × `diagnose_stall.py:72:w < reconstruct.py:464:ego_window_features < diagnose_stall.py:72:w`

### Background activity at each stall (suspect = ≥ 5 % of a core for ≥ 1 s)

No stalled runs.

For comparison, suspects active in non-stalled runs: mds_stores 1/40 (of 40 runs); highest thermal level in non-stalled runs: no change logged (likely 0).

