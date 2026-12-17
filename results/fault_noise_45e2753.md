# Fault layer under real-world measurement error

Commit `45e2753` · 2026-12-17T21:54:12+00:00 · Apple M5 · `python scripts/eval_fault_noise.py --pairs /Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json --trials 200 --clicked-pairs /Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/av2_ideal_jitter3_fbe51b7/pairs.json` · 383 s

Noise measured on KITTI (/Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json); 200 trials per sample and level, seed 1.
Scale = multiple of the measured error (0 = the reconstruction as is).

Counts; in brackets, how many of them the UI labels low confidence.

| Scenarios | Noise model | Scale | Trials | Correct | Abstained | Wrong driver | Right driver, wrong rule |
|---|---|---|---|---|---|---|---|
| all (16) | baseline | 0 | 16 | 3 (2 low) | 13 | 0 (0 low) | 0 (0 low) |
| all (16) | clicked/smooth | 1 | 3200 | 733 (396 low) | 2461 | 6 (0 low) | 0 (0 low) |
| all (16) | clicked/harsh | 1 | 3200 | 711 (388 low) | 2479 | 10 (0 low) | 0 (0 low) |
| all (16) | clicked/smooth | 2 | 3200 | 748 (369 low) | 2413 | 39 (0 low) | 0 (0 low) |
| all (16) | auto/smooth | 1 | 3200 | 581 (352 low) | 2589 | 30 (27 low) | 0 (0 low) |
| all (16) | auto/harsh | 1 | 3200 | 559 (329 low) | 2594 | 47 (38 low) | 0 (0 low) |
| all (16) | auto/smooth | 2 | 3200 | 526 (268 low) | 2625 | 49 (43 low) | 0 (0 low) |
| all (16) | oracle/smooth | 1 | 3200 | 604 (400 low) | 2595 | 1 (1 low) | 0 (0 low) |
| all (16) | low_confidence/smooth | 1 | 3200 | 568 (364 low) | 2625 | 7 (0 low) | 0 (0 low) |
| auto-selected (12) | baseline | 0 | 12 | 2 (2 low) | 10 | 0 (0 low) | 0 (0 low) |
| auto-selected (12) | clicked/smooth | 1 | 2400 | 533 (396 low) | 1861 | 6 (0 low) | 0 (0 low) |
| auto-selected (12) | clicked/harsh | 1 | 2400 | 511 (388 low) | 1879 | 10 (0 low) | 0 (0 low) |
| auto-selected (12) | clicked/smooth | 2 | 2400 | 548 (369 low) | 1813 | 39 (0 low) | 0 (0 low) |
| auto-selected (12) | auto/smooth | 1 | 2400 | 381 (352 low) | 2016 | 3 (0 low) | 0 (0 low) |
| auto-selected (12) | auto/harsh | 1 | 2400 | 359 (329 low) | 2032 | 9 (0 low) | 0 (0 low) |
| auto-selected (12) | auto/smooth | 2 | 2400 | 326 (268 low) | 2068 | 6 (0 low) | 0 (0 low) |
| auto-selected (12) | oracle/smooth | 1 | 2400 | 404 (400 low) | 1996 | 0 (0 low) | 0 (0 low) |
| auto-selected (12) | low_confidence/smooth | 1 | 2400 | 368 (364 low) | 2025 | 7 (0 low) | 0 (0 low) |
| tapped (4) | baseline | 0 | 4 | 1 (0 low) | 3 | 0 (0 low) | 0 (0 low) |
| tapped (4) | clicked/smooth | 1 | 800 | 200 (0 low) | 600 | 0 (0 low) | 0 (0 low) |
| tapped (4) | clicked/harsh | 1 | 800 | 200 (0 low) | 600 | 0 (0 low) | 0 (0 low) |
| tapped (4) | clicked/smooth | 2 | 800 | 200 (0 low) | 600 | 0 (0 low) | 0 (0 low) |
| tapped (4) | auto/smooth | 1 | 800 | 200 (0 low) | 573 | 27 (27 low) | 0 (0 low) |
| tapped (4) | auto/harsh | 1 | 800 | 200 (0 low) | 562 | 38 (38 low) | 0 (0 low) |
| tapped (4) | auto/smooth | 2 | 800 | 200 (0 low) | 557 | 43 (43 low) | 0 (0 low) |
| tapped (4) | oracle/smooth | 1 | 800 | 200 (0 low) | 599 | 1 (1 low) | 0 (0 low) |
| tapped (4) | low_confidence/smooth | 1 | 800 | 200 (0 low) | 600 | 0 (0 low) | 0 (0 low) |

## Per sample

| Sample | Model | Scale | Trials | Correct | Abstained | Wrong driver | Wrong rule |
|---|---|---|---|---|---|---|---|
| left-turn | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| left-turn | clicked/smooth | 1 | 200 | 29 (0) | 171 | 0 (0) | 0 |
| left-turn | clicked/harsh | 1 | 200 | 31 (0) | 169 | 0 (0) | 0 |
| left-turn | clicked/smooth | 2 | 200 | 17 (0) | 183 | 0 (0) | 0 |
| left-turn | auto/smooth | 1 | 200 | 5 (0) | 195 | 0 (0) | 0 |
| left-turn | auto/harsh | 1 | 200 | 2 (0) | 198 | 0 (0) | 0 |
| left-turn | auto/smooth | 2 | 200 | 8 (0) | 192 | 0 (0) | 0 |
| left-turn | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| left-turn | low_confidence/smooth | 1 | 200 | 3 (0) | 197 | 0 (0) | 0 |
| red-light | baseline | 0 | 1 | 1 (1) | 0 | 0 (0) | 0 |
| red-light | clicked/smooth | 1 | 200 | 200 (200) | 0 | 0 (0) | 0 |
| red-light | clicked/harsh | 1 | 200 | 200 (200) | 0 | 0 (0) | 0 |
| red-light | clicked/smooth | 2 | 200 | 200 (200) | 0 | 0 (0) | 0 |
| red-light | auto/smooth | 1 | 200 | 192 (192) | 8 | 0 (0) | 0 |
| red-light | auto/harsh | 1 | 200 | 175 (175) | 25 | 0 (0) | 0 |
| red-light | auto/smooth | 2 | 200 | 154 (154) | 46 | 0 (0) | 0 |
| red-light | oracle/smooth | 1 | 200 | 200 (200) | 0 | 0 (0) | 0 |
| red-light | low_confidence/smooth | 1 | 200 | 200 (200) | 0 | 0 (0) | 0 |
| rear-end | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| rear-end | clicked/smooth | 1 | 200 | 2 (0) | 192 | 6 (0) | 0 |
| rear-end | clicked/harsh | 1 | 200 | 3 (0) | 187 | 10 (0) | 0 |
| rear-end | clicked/smooth | 2 | 200 | 16 (0) | 168 | 16 (0) | 0 |
| rear-end | auto/smooth | 1 | 200 | 0 (0) | 199 | 1 (0) | 0 |
| rear-end | auto/harsh | 1 | 200 | 0 (0) | 196 | 4 (0) | 0 |
| rear-end | auto/smooth | 2 | 200 | 0 (0) | 199 | 1 (0) | 0 |
| rear-end | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| rear-end | low_confidence/smooth | 1 | 200 | 0 (0) | 193 | 7 (0) | 0 |
| expanded/centre-line-barely | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/centre-line-barely | clicked/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/centre-line-barely | clicked/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/centre-line-barely | clicked/smooth | 2 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/centre-line-barely | auto/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/centre-line-barely | auto/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/centre-line-barely | auto/smooth | 2 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/centre-line-barely | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/centre-line-barely | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| lane-change | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| lane-change | clicked/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| lane-change | clicked/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| lane-change | clicked/smooth | 2 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| lane-change | auto/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| lane-change | auto/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| lane-change | auto/smooth | 2 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| lane-change | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| lane-change | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/head-on | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/head-on | clicked/smooth | 1 | 200 | 72 (0) | 128 | 0 (0) | 0 |
| expanded/head-on | clicked/harsh | 1 | 200 | 44 (0) | 156 | 0 (0) | 0 |
| expanded/head-on | clicked/smooth | 2 | 200 | 96 (0) | 104 | 0 (0) | 0 |
| expanded/head-on | auto/smooth | 1 | 200 | 19 (0) | 181 | 0 (0) | 0 |
| expanded/head-on | auto/harsh | 1 | 200 | 21 (0) | 179 | 0 (0) | 0 |
| expanded/head-on | auto/smooth | 2 | 200 | 40 (0) | 160 | 0 (0) | 0 |
| expanded/head-on | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/head-on | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/lane-change-camera-car | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/lane-change-camera-car | clicked/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/lane-change-camera-car | clicked/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/lane-change-camera-car | clicked/smooth | 2 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/lane-change-camera-car | auto/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/lane-change-camera-car | auto/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/lane-change-camera-car | auto/smooth | 2 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/lane-change-camera-car | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/lane-change-camera-car | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/left-turn-camera-car | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/left-turn-camera-car | clicked/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/left-turn-camera-car | clicked/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/left-turn-camera-car | clicked/smooth | 2 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/left-turn-camera-car | auto/smooth | 1 | 200 | 0 (0) | 173 | 27 (27) | 0 |
| expanded/left-turn-camera-car | auto/harsh | 1 | 200 | 0 (0) | 162 | 38 (38) | 0 |
| expanded/left-turn-camera-car | auto/smooth | 2 | 200 | 0 (0) | 157 | 43 (43) | 0 |
| expanded/left-turn-camera-car | oracle/smooth | 1 | 200 | 0 (0) | 199 | 1 (1) | 0 |
| expanded/left-turn-camera-car | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/left-turn-late | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/left-turn-late | clicked/smooth | 1 | 200 | 10 (0) | 190 | 0 (0) | 0 |
| expanded/left-turn-late | clicked/harsh | 1 | 200 | 24 (0) | 176 | 0 (0) | 0 |
| expanded/left-turn-late | clicked/smooth | 2 | 200 | 6 (0) | 194 | 0 (0) | 0 |
| expanded/left-turn-late | auto/smooth | 1 | 200 | 3 (0) | 197 | 0 (0) | 0 |
| expanded/left-turn-late | auto/harsh | 1 | 200 | 2 (0) | 198 | 0 (0) | 0 |
| expanded/left-turn-late | auto/smooth | 2 | 200 | 5 (0) | 195 | 0 (0) | 0 |
| expanded/left-turn-late | oracle/smooth | 1 | 200 | 3 (0) | 197 | 0 (0) | 0 |
| expanded/left-turn-late | low_confidence/smooth | 1 | 200 | 1 (0) | 199 | 0 (0) | 0 |
| expanded/rear-end-drift | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/rear-end-drift | clicked/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-drift | clicked/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-drift | clicked/smooth | 2 | 200 | 0 (0) | 195 | 5 (0) | 0 |
| expanded/rear-end-drift | auto/smooth | 1 | 200 | 0 (0) | 199 | 1 (0) | 0 |
| expanded/rear-end-drift | auto/harsh | 1 | 200 | 0 (0) | 197 | 3 (0) | 0 |
| expanded/rear-end-drift | auto/smooth | 2 | 200 | 0 (0) | 198 | 2 (0) | 0 |
| expanded/rear-end-drift | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-drift | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-longer-gap | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/rear-end-longer-gap | clicked/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-longer-gap | clicked/harsh | 1 | 200 | 1 (0) | 199 | 0 (0) | 0 |
| expanded/rear-end-longer-gap | clicked/smooth | 2 | 200 | 19 (0) | 171 | 10 (0) | 0 |
| expanded/rear-end-longer-gap | auto/smooth | 1 | 200 | 0 (0) | 199 | 1 (0) | 0 |
| expanded/rear-end-longer-gap | auto/harsh | 1 | 200 | 0 (0) | 198 | 2 (0) | 0 |
| expanded/rear-end-longer-gap | auto/smooth | 2 | 200 | 0 (0) | 199 | 1 (0) | 0 |
| expanded/rear-end-longer-gap | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-longer-gap | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-weave | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/rear-end-weave | clicked/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-weave | clicked/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-weave | clicked/smooth | 2 | 200 | 13 (0) | 179 | 8 (0) | 0 |
| expanded/rear-end-weave | auto/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-weave | auto/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-weave | auto/smooth | 2 | 200 | 0 (0) | 198 | 2 (0) | 0 |
| expanded/rear-end-weave | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/rear-end-weave | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/red-light-camera-car | baseline | 0 | 1 | 1 (0) | 0 | 0 (0) | 0 |
| expanded/red-light-camera-car | clicked/smooth | 1 | 200 | 200 (0) | 0 | 0 (0) | 0 |
| expanded/red-light-camera-car | clicked/harsh | 1 | 200 | 200 (0) | 0 | 0 (0) | 0 |
| expanded/red-light-camera-car | clicked/smooth | 2 | 200 | 200 (0) | 0 | 0 (0) | 0 |
| expanded/red-light-camera-car | auto/smooth | 1 | 200 | 200 (0) | 0 | 0 (0) | 0 |
| expanded/red-light-camera-car | auto/harsh | 1 | 200 | 200 (0) | 0 | 0 (0) | 0 |
| expanded/red-light-camera-car | auto/smooth | 2 | 200 | 200 (0) | 0 | 0 (0) | 0 |
| expanded/red-light-camera-car | oracle/smooth | 1 | 200 | 200 (0) | 0 | 0 (0) | 0 |
| expanded/red-light-camera-car | low_confidence/smooth | 1 | 200 | 200 (0) | 0 | 0 (0) | 0 |
| expanded/red-light-speeding | baseline | 0 | 1 | 1 (1) | 0 | 0 (0) | 0 |
| expanded/red-light-speeding | clicked/smooth | 1 | 200 | 196 (196) | 4 | 0 (0) | 0 |
| expanded/red-light-speeding | clicked/harsh | 1 | 200 | 188 (188) | 12 | 0 (0) | 0 |
| expanded/red-light-speeding | clicked/smooth | 2 | 200 | 169 (169) | 31 | 0 (0) | 0 |
| expanded/red-light-speeding | auto/smooth | 1 | 200 | 160 (160) | 40 | 0 (0) | 0 |
| expanded/red-light-speeding | auto/harsh | 1 | 200 | 154 (154) | 46 | 0 (0) | 0 |
| expanded/red-light-speeding | auto/smooth | 2 | 200 | 114 (114) | 86 | 0 (0) | 0 |
| expanded/red-light-speeding | oracle/smooth | 1 | 200 | 200 (200) | 0 | 0 (0) | 0 |
| expanded/red-light-speeding | low_confidence/smooth | 1 | 200 | 164 (164) | 36 | 0 (0) | 0 |
| expanded/stop-sign-rolling | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/stop-sign-rolling | clicked/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/stop-sign-rolling | clicked/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/stop-sign-rolling | clicked/smooth | 2 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/stop-sign-rolling | auto/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/stop-sign-rolling | auto/harsh | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/stop-sign-rolling | auto/smooth | 2 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/stop-sign-rolling | oracle/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/stop-sign-rolling | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |
| expanded/turn-barely-crosses | baseline | 0 | 1 | 0 (0) | 1 | 0 (0) | 0 |
| expanded/turn-barely-crosses | clicked/smooth | 1 | 200 | 24 (0) | 176 | 0 (0) | 0 |
| expanded/turn-barely-crosses | clicked/harsh | 1 | 200 | 20 (0) | 180 | 0 (0) | 0 |
| expanded/turn-barely-crosses | clicked/smooth | 2 | 200 | 12 (0) | 188 | 0 (0) | 0 |
| expanded/turn-barely-crosses | auto/smooth | 1 | 200 | 2 (0) | 198 | 0 (0) | 0 |
| expanded/turn-barely-crosses | auto/harsh | 1 | 200 | 5 (0) | 195 | 0 (0) | 0 |
| expanded/turn-barely-crosses | auto/smooth | 2 | 200 | 5 (0) | 195 | 0 (0) | 0 |
| expanded/turn-barely-crosses | oracle/smooth | 1 | 200 | 1 (0) | 199 | 0 (0) | 0 |
| expanded/turn-barely-crosses | low_confidence/smooth | 1 | 200 | 0 (0) | 200 | 0 (0) | 0 |

## Wrong-driver trials (up to 10 per scenario and level)

- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.15246636771300448, 'B': 0.8475336322869955}, normal confidence, fired [('failed_to_avoid', 'A', 0.068), ('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car oracle/smooth x1: split {'A': 0.0, 'B': 1.0}, low confidence, fired [('red_light', 'B', 0.423)]
- expanded/rear-end-drift clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift clicked/smooth x2: split {'A': 0.1522491349480969, 'B': 0.8477508650519031}, normal confidence, fired [('failed_to_avoid', 'A', 0.066), ('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift auto/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift auto/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift auto/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift auto/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift auto/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-drift auto/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.367)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap auto/smooth x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap auto/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap auto/harsh x1: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-longer-gap auto/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.31)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave auto/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave auto/smooth x2: split {'A': 0.0, 'B': 1.0}, normal confidence, fired [('unsafe_lane_change', 'B', 0.378)]
