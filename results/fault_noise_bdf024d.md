# Fault layer under real-world measurement error

Commit `bdf024d` · 2026-12-13T00:01:18+00:00 · Apple M5 · `python scripts/eval_fault_noise.py --pairs /Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json --trials 200` · 501 s

Noise measured on KITTI (/Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json); 200 trials per sample and level, seed 1.
Scale = multiple of the measured error (0 = the reconstruction as is).

| Scenarios | Noise model | Scale | Trials | Correct | Abstained | Wrong driver | Right driver, wrong rule |
|---|---|---|---|---|---|---|---|
| all (16) | baseline | 0 | 16 | 0.188 | 0.812 | 0.000 | 0.000 |
| all (16) | clean/realistic/smooth | 1 | 3200 | 0.163 | 0.811 | 0.026 | 0.000 |
| all (16) | clean/realistic/harsh | 1 | 3200 | 0.150 | 0.819 | 0.031 | 0.000 |
| all (16) | clean/realistic/smooth | 2 | 3200 | 0.163 | 0.792 | 0.045 | 0.000 |
| all (16) | clean/oracle/smooth | 1 | 3200 | 0.154 | 0.845 | 0.001 | 0.000 |
| all (16) | clean/realistic_lowconf/smooth | 1 | 3200 | 0.161 | 0.818 | 0.021 | 0.000 |
| all (16) | clean/realistic_lowconf/harsh | 1 | 3200 | 0.155 | 0.835 | 0.011 | 0.000 |
| auto-selected (12) | baseline | 0 | 12 | 0.167 | 0.833 | 0.000 | 0.000 |
| auto-selected (12) | clean/realistic/smooth | 1 | 2400 | 0.134 | 0.845 | 0.021 | 0.000 |
| auto-selected (12) | clean/realistic/harsh | 1 | 2400 | 0.117 | 0.854 | 0.029 | 0.000 |
| auto-selected (12) | clean/realistic/smooth | 2 | 2400 | 0.134 | 0.825 | 0.042 | 0.000 |
| auto-selected (12) | clean/oracle/smooth | 1 | 2400 | 0.122 | 0.877 | 0.001 | 0.000 |
| auto-selected (12) | clean/realistic_lowconf/smooth | 1 | 2400 | 0.131 | 0.841 | 0.028 | 0.000 |
| auto-selected (12) | clean/realistic_lowconf/harsh | 1 | 2400 | 0.123 | 0.863 | 0.014 | 0.000 |
| tapped (4) | baseline | 0 | 4 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | clean/realistic/smooth | 1 | 800 | 0.250 | 0.709 | 0.041 | 0.000 |
| tapped (4) | clean/realistic/harsh | 1 | 800 | 0.250 | 0.714 | 0.036 | 0.000 |
| tapped (4) | clean/realistic/smooth | 2 | 800 | 0.250 | 0.695 | 0.055 | 0.000 |
| tapped (4) | clean/oracle/smooth | 1 | 800 | 0.250 | 0.749 | 0.001 | 0.000 |
| tapped (4) | clean/realistic_lowconf/smooth | 1 | 800 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | clean/realistic_lowconf/harsh | 1 | 800 | 0.250 | 0.750 | 0.000 | 0.000 |

## Per sample

| Sample | Model | Scale | Trials | Correct | Abstained | Wrong driver | Wrong rule |
|---|---|---|---|---|---|---|---|
| left-turn | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| left-turn | clean/realistic/smooth | 1 | 200 | 2 | 198 | 0 | 0 |
| left-turn | clean/realistic/harsh | 1 | 200 | 2 | 198 | 0 | 0 |
| left-turn | clean/realistic/smooth | 2 | 200 | 2 | 198 | 0 | 0 |
| left-turn | clean/oracle/smooth | 1 | 200 | 2 | 198 | 0 | 0 |
| left-turn | clean/realistic_lowconf/smooth | 1 | 200 | 4 | 196 | 0 | 0 |
| left-turn | clean/realistic_lowconf/harsh | 1 | 200 | 4 | 196 | 0 | 0 |
| red-light | baseline | 0 | 1 | 1 | 0 | 0 | 0 |
| red-light | clean/realistic/smooth | 1 | 200 | 186 | 14 | 0 | 0 |
| red-light | clean/realistic/harsh | 1 | 200 | 173 | 27 | 0 | 0 |
| red-light | clean/realistic/smooth | 2 | 200 | 165 | 35 | 0 | 0 |
| red-light | clean/oracle/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| red-light | clean/realistic_lowconf/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| red-light | clean/realistic_lowconf/harsh | 1 | 200 | 199 | 1 | 0 | 0 |
| rear-end | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| rear-end | clean/realistic/smooth | 1 | 200 | 0 | 189 | 11 | 0 |
| rear-end | clean/realistic/harsh | 1 | 200 | 0 | 175 | 25 | 0 |
| rear-end | clean/realistic/smooth | 2 | 200 | 0 | 173 | 27 | 0 |
| rear-end | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| rear-end | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 183 | 17 | 0 |
| rear-end | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 189 | 11 | 0 |
| expanded/centre-line-barely | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/cut-in | baseline | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/cut-in | clean/realistic/smooth | 1 | 200 | 36 | 164 | 0 | 0 |
| expanded/cut-in | clean/realistic/harsh | 1 | 200 | 32 | 168 | 0 | 0 |
| expanded/cut-in | clean/realistic/smooth | 2 | 200 | 45 | 155 | 0 | 0 |
| expanded/cut-in | clean/oracle/smooth | 1 | 200 | 8 | 192 | 0 | 0 |
| expanded/cut-in | clean/realistic_lowconf/smooth | 1 | 200 | 67 | 133 | 0 | 0 |
| expanded/cut-in | clean/realistic_lowconf/harsh | 1 | 200 | 47 | 153 | 0 | 0 |
| expanded/head-on | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/head-on | clean/realistic/smooth | 1 | 200 | 12 | 188 | 0 | 0 |
| expanded/head-on | clean/realistic/harsh | 1 | 200 | 9 | 191 | 0 | 0 |
| expanded/head-on | clean/realistic/smooth | 2 | 200 | 48 | 152 | 0 | 0 |
| expanded/head-on | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/head-on | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/head-on | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-camera-car | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-camera-car | clean/realistic/smooth | 1 | 200 | 0 | 167 | 33 | 0 |
| expanded/left-turn-camera-car | clean/realistic/harsh | 1 | 200 | 0 | 171 | 29 | 0 |
| expanded/left-turn-camera-car | clean/realistic/smooth | 2 | 200 | 0 | 156 | 44 | 0 |
| expanded/left-turn-camera-car | clean/oracle/smooth | 1 | 200 | 0 | 199 | 1 | 0 |
| expanded/left-turn-camera-car | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-camera-car | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-late | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/smooth | 1 | 200 | 3 | 197 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/harsh | 1 | 200 | 3 | 197 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/smooth | 2 | 200 | 6 | 194 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/smooth | 1 | 200 | 1 | 199 | 0 | 0 |
| expanded/left-turn-late | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-late | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-drift | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clean/realistic/smooth | 1 | 200 | 0 | 190 | 10 | 0 |
| expanded/rear-end-drift | clean/realistic/harsh | 1 | 200 | 0 | 178 | 22 | 0 |
| expanded/rear-end-drift | clean/realistic/smooth | 2 | 200 | 0 | 175 | 25 | 0 |
| expanded/rear-end-drift | clean/oracle/smooth | 1 | 200 | 0 | 199 | 1 | 0 |
| expanded/rear-end-drift | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 187 | 13 | 0 |
| expanded/rear-end-drift | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 192 | 8 | 0 |
| expanded/rear-end-longer-gap | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/smooth | 1 | 200 | 0 | 181 | 19 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/harsh | 1 | 200 | 0 | 196 | 4 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/smooth | 2 | 200 | 0 | 176 | 24 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/smooth | 1 | 200 | 0 | 199 | 1 | 0 |
| expanded/rear-end-longer-gap | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 189 | 11 | 0 |
| expanded/rear-end-longer-gap | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-weave | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clean/realistic/smooth | 1 | 200 | 0 | 189 | 11 | 0 |
| expanded/rear-end-weave | clean/realistic/harsh | 1 | 200 | 0 | 182 | 18 | 0 |
| expanded/rear-end-weave | clean/realistic/smooth | 2 | 200 | 0 | 176 | 24 | 0 |
| expanded/rear-end-weave | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-weave | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 174 | 26 | 0 |
| expanded/rear-end-weave | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 185 | 15 | 0 |
| expanded/red-light-camera-car | baseline | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic/harsh | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic/smooth | 2 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/oracle/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic_lowconf/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic_lowconf/harsh | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-speeding | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/smooth | 1 | 200 | 80 | 120 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/harsh | 1 | 200 | 58 | 142 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/smooth | 2 | 200 | 54 | 146 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/smooth | 1 | 200 | 83 | 117 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic_lowconf/smooth | 1 | 200 | 44 | 156 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic_lowconf/harsh | 1 | 200 | 44 | 156 | 0 | 0 |
| expanded/stop-sign-rolling | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic_lowconf/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/turn-barely-crosses | baseline | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/smooth | 1 | 200 | 3 | 197 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/harsh | 1 | 200 | 4 | 196 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/smooth | 2 | 200 | 1 | 199 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic_lowconf/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic_lowconf/harsh | 1 | 200 | 1 | 199 | 0 | 0 |

## Wrong-driver trials (up to 10 per scenario and level)

- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- rear-end clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.495)]
- expanded/left-turn-camera-car clean/oracle/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('red_light', 'B', 0.423)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/oracle/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-drift clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/oracle/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.32)]
- expanded/rear-end-longer-gap clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.315)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
- expanded/rear-end-weave clean/realistic_lowconf/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.378)]
