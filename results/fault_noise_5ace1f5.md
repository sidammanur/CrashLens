# Fault layer under real-world measurement error

Commit `5ace1f5` · 2026-12-13T00:41:45+00:00 · Apple M5 · `python scripts/eval_fault_noise.py --pairs /Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json --trials 200 --clicked-pairs /Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/av2_ideal_jitter3_fbe51b7/pairs.json` · 586 s

Noise measured on KITTI (/Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json); 200 trials per sample and level, seed 1.
Scale = multiple of the measured error (0 = the reconstruction as is).

| Scenarios | Noise model | Scale | Trials | Correct | Abstained | Wrong driver | Right driver, wrong rule |
|---|---|---|---|---|---|---|---|
| all (16) | baseline | 0 | 16 | 0.125 | 0.875 | 0.000 | 0.000 |
| all (16) | clicked/smooth | 1 | 3200 | 0.189 | 0.808 | 0.003 | 0.000 |
| all (16) | clicked/harsh | 1 | 3200 | 0.181 | 0.811 | 0.008 | 0.000 |
| all (16) | clicked/smooth | 2 | 3200 | 0.210 | 0.778 | 0.012 | 0.000 |
| all (16) | auto/smooth | 1 | 3200 | 0.151 | 0.839 | 0.010 | 0.000 |
| all (16) | auto/harsh | 1 | 3200 | 0.145 | 0.841 | 0.014 | 0.000 |
| all (16) | auto/smooth | 2 | 3200 | 0.147 | 0.838 | 0.015 | 0.000 |
| all (16) | oracle/smooth | 1 | 3200 | 0.155 | 0.845 | 0.000 | 0.000 |
| all (16) | low_confidence/smooth | 1 | 3200 | 0.141 | 0.856 | 0.003 | 0.000 |
| auto-selected (12) | baseline | 0 | 12 | 0.083 | 0.917 | 0.000 | 0.000 |
| auto-selected (12) | clicked/smooth | 1 | 2400 | 0.168 | 0.828 | 0.004 | 0.000 |
| auto-selected (12) | clicked/harsh | 1 | 2400 | 0.158 | 0.831 | 0.011 | 0.000 |
| auto-selected (12) | clicked/smooth | 2 | 2400 | 0.196 | 0.788 | 0.016 | 0.000 |
| auto-selected (12) | auto/smooth | 1 | 2400 | 0.117 | 0.880 | 0.002 | 0.000 |
| auto-selected (12) | auto/harsh | 1 | 2400 | 0.110 | 0.887 | 0.003 | 0.000 |
| auto-selected (12) | auto/smooth | 2 | 2400 | 0.112 | 0.886 | 0.002 | 0.000 |
| auto-selected (12) | oracle/smooth | 1 | 2400 | 0.123 | 0.877 | 0.000 | 0.000 |
| auto-selected (12) | low_confidence/smooth | 1 | 2400 | 0.105 | 0.892 | 0.003 | 0.000 |
| tapped (4) | baseline | 0 | 4 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | clicked/smooth | 1 | 800 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | clicked/harsh | 1 | 800 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | clicked/smooth | 2 | 800 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | auto/smooth | 1 | 800 | 0.250 | 0.716 | 0.034 | 0.000 |
| tapped (4) | auto/harsh | 1 | 800 | 0.250 | 0.703 | 0.048 | 0.000 |
| tapped (4) | auto/smooth | 2 | 800 | 0.250 | 0.696 | 0.054 | 0.000 |
| tapped (4) | oracle/smooth | 1 | 800 | 0.250 | 0.749 | 0.001 | 0.000 |
| tapped (4) | low_confidence/smooth | 1 | 800 | 0.250 | 0.750 | 0.000 | 0.000 |

## Per sample

| Sample | Model | Scale | Trials | Correct | Abstained | Wrong driver | Wrong rule |
|---|---|---|---|---|---|---|---|
| left-turn | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| left-turn | clicked/smooth | 1 | 200 | 32 | 168 | 0 | 0 |
| left-turn | clicked/harsh | 1 | 200 | 31 | 169 | 0 | 0 |
| left-turn | clicked/smooth | 2 | 200 | 17 | 183 | 0 | 0 |
| left-turn | auto/smooth | 1 | 200 | 4 | 196 | 0 | 0 |
| left-turn | auto/harsh | 1 | 200 | 3 | 197 | 0 | 0 |
| left-turn | auto/smooth | 2 | 200 | 7 | 193 | 0 | 0 |
| left-turn | oracle/smooth | 1 | 200 | 2 | 198 | 0 | 0 |
| left-turn | low_confidence/smooth | 1 | 200 | 4 | 196 | 0 | 0 |
| red-light | baseline | 0 | 1 | 1 | 0 | 0 | 0 |
| red-light | clicked/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| red-light | clicked/harsh | 1 | 200 | 200 | 0 | 0 | 0 |
| red-light | clicked/smooth | 2 | 200 | 200 | 0 | 0 | 0 |
| red-light | auto/smooth | 1 | 200 | 192 | 8 | 0 | 0 |
| red-light | auto/harsh | 1 | 200 | 175 | 25 | 0 | 0 |
| red-light | auto/smooth | 2 | 200 | 154 | 46 | 0 | 0 |
| red-light | oracle/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| red-light | low_confidence/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| rear-end | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| rear-end | clicked/smooth | 1 | 200 | 2 | 192 | 6 | 0 |
| rear-end | clicked/harsh | 1 | 200 | 3 | 187 | 10 | 0 |
| rear-end | clicked/smooth | 2 | 200 | 16 | 168 | 16 | 0 |
| rear-end | auto/smooth | 1 | 200 | 0 | 199 | 1 | 0 |
| rear-end | auto/harsh | 1 | 200 | 0 | 196 | 4 | 0 |
| rear-end | auto/smooth | 2 | 200 | 0 | 199 | 1 | 0 |
| rear-end | oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| rear-end | low_confidence/smooth | 1 | 200 | 0 | 194 | 6 | 0 |
| expanded/centre-line-barely | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/centre-line-barely | clicked/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clicked/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clicked/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | auto/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | auto/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | auto/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/cut-in | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/cut-in | clicked/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/cut-in | clicked/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/cut-in | clicked/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/cut-in | auto/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/cut-in | auto/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/cut-in | auto/smooth | 2 | 200 | 1 | 199 | 0 | 0 |
| expanded/cut-in | oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/cut-in | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/head-on | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/head-on | clicked/smooth | 1 | 200 | 40 | 160 | 0 | 0 |
| expanded/head-on | clicked/harsh | 1 | 200 | 10 | 190 | 0 | 0 |
| expanded/head-on | clicked/smooth | 2 | 200 | 79 | 121 | 0 | 0 |
| expanded/head-on | auto/smooth | 1 | 200 | 10 | 190 | 0 | 0 |
| expanded/head-on | auto/harsh | 1 | 200 | 11 | 189 | 0 | 0 |
| expanded/head-on | auto/smooth | 2 | 200 | 37 | 163 | 0 | 0 |
| expanded/head-on | oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/head-on | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/lane-change-camera-car | clicked/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clicked/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clicked/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | auto/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | auto/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | auto/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-camera-car | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-camera-car | clicked/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-camera-car | clicked/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-camera-car | clicked/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-camera-car | auto/smooth | 1 | 200 | 0 | 173 | 27 | 0 |
| expanded/left-turn-camera-car | auto/harsh | 1 | 200 | 0 | 162 | 38 | 0 |
| expanded/left-turn-camera-car | auto/smooth | 2 | 200 | 0 | 157 | 43 | 0 |
| expanded/left-turn-camera-car | oracle/smooth | 1 | 200 | 0 | 199 | 1 | 0 |
| expanded/left-turn-camera-car | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-late | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clicked/smooth | 1 | 200 | 11 | 189 | 0 | 0 |
| expanded/left-turn-late | clicked/harsh | 1 | 200 | 19 | 181 | 0 | 0 |
| expanded/left-turn-late | clicked/smooth | 2 | 200 | 7 | 193 | 0 | 0 |
| expanded/left-turn-late | auto/smooth | 1 | 200 | 3 | 197 | 0 | 0 |
| expanded/left-turn-late | auto/harsh | 1 | 200 | 2 | 198 | 0 | 0 |
| expanded/left-turn-late | auto/smooth | 2 | 200 | 4 | 196 | 0 | 0 |
| expanded/left-turn-late | oracle/smooth | 1 | 200 | 3 | 197 | 0 | 0 |
| expanded/left-turn-late | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-drift | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clicked/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-drift | clicked/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-drift | clicked/smooth | 2 | 200 | 0 | 196 | 4 | 0 |
| expanded/rear-end-drift | auto/smooth | 1 | 200 | 0 | 199 | 1 | 0 |
| expanded/rear-end-drift | auto/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-drift | auto/smooth | 2 | 200 | 0 | 199 | 1 | 0 |
| expanded/rear-end-drift | oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-drift | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-longer-gap | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clicked/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-longer-gap | clicked/harsh | 1 | 200 | 1 | 199 | 0 | 0 |
| expanded/rear-end-longer-gap | clicked/smooth | 2 | 200 | 17 | 181 | 2 | 0 |
| expanded/rear-end-longer-gap | auto/smooth | 1 | 200 | 0 | 199 | 1 | 0 |
| expanded/rear-end-longer-gap | auto/harsh | 1 | 200 | 0 | 199 | 1 | 0 |
| expanded/rear-end-longer-gap | auto/smooth | 2 | 200 | 0 | 199 | 1 | 0 |
| expanded/rear-end-longer-gap | oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-longer-gap | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-weave | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clicked/smooth | 1 | 200 | 2 | 195 | 3 | 0 |
| expanded/rear-end-weave | clicked/harsh | 1 | 200 | 5 | 178 | 17 | 0 |
| expanded/rear-end-weave | clicked/smooth | 2 | 200 | 21 | 163 | 16 | 0 |
| expanded/rear-end-weave | auto/smooth | 1 | 200 | 0 | 198 | 2 | 0 |
| expanded/rear-end-weave | auto/harsh | 1 | 200 | 0 | 199 | 1 | 0 |
| expanded/rear-end-weave | auto/smooth | 2 | 200 | 0 | 198 | 2 | 0 |
| expanded/rear-end-weave | oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-weave | low_confidence/smooth | 1 | 200 | 0 | 198 | 2 | 0 |
| expanded/red-light-camera-car | baseline | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clicked/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clicked/harsh | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clicked/smooth | 2 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | auto/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | auto/harsh | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | auto/smooth | 2 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | oracle/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | low_confidence/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-speeding | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clicked/smooth | 1 | 200 | 93 | 107 | 0 | 0 |
| expanded/red-light-speeding | clicked/harsh | 1 | 200 | 89 | 111 | 0 | 0 |
| expanded/red-light-speeding | clicked/smooth | 2 | 200 | 103 | 97 | 0 | 0 |
| expanded/red-light-speeding | auto/smooth | 1 | 200 | 71 | 129 | 0 | 0 |
| expanded/red-light-speeding | auto/harsh | 1 | 200 | 70 | 130 | 0 | 0 |
| expanded/red-light-speeding | auto/smooth | 2 | 200 | 61 | 139 | 0 | 0 |
| expanded/red-light-speeding | oracle/smooth | 1 | 200 | 90 | 110 | 0 | 0 |
| expanded/red-light-speeding | low_confidence/smooth | 1 | 200 | 48 | 152 | 0 | 0 |
| expanded/stop-sign-rolling | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/stop-sign-rolling | clicked/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clicked/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clicked/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | auto/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | auto/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | auto/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/turn-barely-crosses | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clicked/smooth | 1 | 200 | 24 | 176 | 0 | 0 |
| expanded/turn-barely-crosses | clicked/harsh | 1 | 200 | 21 | 179 | 0 | 0 |
| expanded/turn-barely-crosses | clicked/smooth | 2 | 200 | 11 | 189 | 0 | 0 |
| expanded/turn-barely-crosses | auto/smooth | 1 | 200 | 2 | 198 | 0 | 0 |
| expanded/turn-barely-crosses | auto/harsh | 1 | 200 | 4 | 196 | 0 | 0 |
| expanded/turn-barely-crosses | auto/smooth | 2 | 200 | 5 | 195 | 0 | 0 |
| expanded/turn-barely-crosses | oracle/smooth | 1 | 200 | 1 | 199 | 0 | 0 |
| expanded/turn-barely-crosses | low_confidence/smooth | 1 | 200 | 0 | 200 | 0 | 0 |

## Wrong-driver trials (up to 10 per scenario and level)

- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.15246636771300448, 'B': 0.8475336322869955}, fired [('failed_to_avoid', 'A', 0.068), ('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car oracle/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/rear-end-drift clicked/smooth x2: split {'A': 0.1533377395902181, 'B': 0.8466622604097819}, fired [('failed_to_avoid', 'A', 0.058), ('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-weave clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clicked/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave auto/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave auto/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave auto/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave low_confidence/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
