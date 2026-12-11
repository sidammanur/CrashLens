# Fault layer under real-world measurement error

Commit `5c9d5cd` (dirty) · 2026-12-11T20:33:20+00:00 · Apple M5 · `python scripts/eval_fault_noise.py --pairs /Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json --scales 0,1,2 --trials 200` · 228 s

Noise measured on KITTI (/Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json); 200 trials per sample and level, seed 1.
Scale = multiple of the measured error (0 = the reconstruction as is).

| Noise model | Scale | Trials | Correct | Abstained | Wrong driver | Right driver, wrong rule |
|---|---|---|---|---|---|---|
| clean/realistic/smooth | 0 | 12 | 0.167 | 0.833 | 0.000 | 0.000 |
| clean/realistic/smooth | 1 | 2400 | 0.219 | 0.775 | 0.006 | 0.000 |
| clean/realistic/smooth | 2 | 2400 | 0.212 | 0.728 | 0.051 | 0.009 |
| clean/realistic/harsh | 0 | 12 | 0.167 | 0.833 | 0.000 | 0.000 |
| clean/realistic/harsh | 1 | 2400 | 0.228 | 0.767 | 0.004 | 0.001 |
| clean/realistic/harsh | 2 | 2400 | 0.215 | 0.731 | 0.045 | 0.010 |
| clean/oracle/smooth | 0 | 12 | 0.167 | 0.833 | 0.000 | 0.000 |
| clean/oracle/smooth | 1 | 2400 | 0.150 | 0.850 | 0.000 | 0.000 |
| clean/oracle/smooth | 2 | 2400 | 0.187 | 0.810 | 0.004 | 0.000 |
| clean/oracle/harsh | 0 | 12 | 0.167 | 0.833 | 0.000 | 0.000 |
| clean/oracle/harsh | 1 | 2400 | 0.161 | 0.839 | 0.000 | 0.000 |
| clean/oracle/harsh | 2 | 2400 | 0.201 | 0.795 | 0.004 | 0.000 |

## Per sample

| Sample | Model | Scale | Trials | Correct | Abstained | Wrong driver | Wrong rule |
|---|---|---|---|---|---|---|---|
| left-turn | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| left-turn | clean/realistic/smooth | 1 | 200 | 2 | 198 | 0 | 0 |
| left-turn | clean/realistic/smooth | 2 | 200 | 5 | 195 | 0 | 0 |
| left-turn | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| left-turn | clean/realistic/harsh | 1 | 200 | 2 | 198 | 0 | 0 |
| left-turn | clean/realistic/harsh | 2 | 200 | 9 | 191 | 0 | 0 |
| left-turn | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| left-turn | clean/oracle/smooth | 1 | 200 | 1 | 199 | 0 | 0 |
| left-turn | clean/oracle/smooth | 2 | 200 | 1 | 199 | 0 | 0 |
| left-turn | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| left-turn | clean/oracle/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| left-turn | clean/oracle/harsh | 2 | 200 | 4 | 196 | 0 | 0 |
| red-light | clean/realistic/smooth | 0 | 1 | 1 | 0 | 0 | 0 |
| red-light | clean/realistic/smooth | 1 | 200 | 188 | 12 | 0 | 0 |
| red-light | clean/realistic/smooth | 2 | 200 | 161 | 39 | 0 | 0 |
| red-light | clean/realistic/harsh | 0 | 1 | 1 | 0 | 0 | 0 |
| red-light | clean/realistic/harsh | 1 | 200 | 177 | 23 | 0 | 0 |
| red-light | clean/realistic/harsh | 2 | 200 | 145 | 55 | 0 | 0 |
| red-light | clean/oracle/smooth | 0 | 1 | 1 | 0 | 0 | 0 |
| red-light | clean/oracle/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| red-light | clean/oracle/smooth | 2 | 200 | 199 | 1 | 0 | 0 |
| red-light | clean/oracle/harsh | 0 | 1 | 1 | 0 | 0 | 0 |
| red-light | clean/oracle/harsh | 1 | 200 | 200 | 0 | 0 | 0 |
| red-light | clean/oracle/harsh | 2 | 200 | 194 | 6 | 0 | 0 |
| rear-end | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| rear-end | clean/realistic/smooth | 1 | 200 | 50 | 149 | 1 | 0 |
| rear-end | clean/realistic/smooth | 2 | 200 | 51 | 106 | 43 | 0 |
| rear-end | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| rear-end | clean/realistic/harsh | 1 | 200 | 57 | 140 | 3 | 0 |
| rear-end | clean/realistic/harsh | 2 | 200 | 51 | 124 | 25 | 0 |
| rear-end | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| rear-end | clean/oracle/smooth | 1 | 200 | 13 | 187 | 0 | 0 |
| rear-end | clean/oracle/smooth | 2 | 200 | 35 | 163 | 2 | 0 |
| rear-end | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| rear-end | clean/oracle/harsh | 1 | 200 | 22 | 178 | 0 | 0 |
| rear-end | clean/oracle/harsh | 2 | 200 | 45 | 153 | 2 | 0 |
| expanded/centre-line-barely | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/realistic/harsh | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/centre-line-barely | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/oracle/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/centre-line-barely | clean/oracle/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/centre-line-barely | clean/oracle/harsh | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/cut-in | clean/realistic/smooth | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/cut-in | clean/realistic/smooth | 1 | 200 | 35 | 164 | 0 | 1 |
| expanded/cut-in | clean/realistic/smooth | 2 | 200 | 54 | 125 | 0 | 21 |
| expanded/cut-in | clean/realistic/harsh | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/cut-in | clean/realistic/harsh | 1 | 200 | 45 | 152 | 0 | 3 |
| expanded/cut-in | clean/realistic/harsh | 2 | 200 | 38 | 139 | 0 | 23 |
| expanded/cut-in | clean/oracle/smooth | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/cut-in | clean/oracle/smooth | 1 | 200 | 24 | 176 | 0 | 0 |
| expanded/cut-in | clean/oracle/smooth | 2 | 200 | 19 | 181 | 0 | 0 |
| expanded/cut-in | clean/oracle/harsh | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/cut-in | clean/oracle/harsh | 1 | 200 | 28 | 172 | 0 | 0 |
| expanded/cut-in | clean/oracle/harsh | 2 | 200 | 29 | 171 | 0 | 0 |
| expanded/head-on | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/head-on | clean/realistic/smooth | 1 | 200 | 10 | 190 | 0 | 0 |
| expanded/head-on | clean/realistic/smooth | 2 | 200 | 40 | 160 | 0 | 0 |
| expanded/head-on | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/head-on | clean/realistic/harsh | 1 | 200 | 12 | 188 | 0 | 0 |
| expanded/head-on | clean/realistic/harsh | 2 | 200 | 48 | 152 | 0 | 0 |
| expanded/head-on | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/head-on | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/head-on | clean/oracle/smooth | 2 | 200 | 3 | 197 | 0 | 0 |
| expanded/head-on | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/head-on | clean/oracle/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/head-on | clean/oracle/harsh | 2 | 200 | 8 | 192 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/smooth | 1 | 200 | 6 | 194 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/smooth | 2 | 200 | 6 | 194 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/harsh | 1 | 200 | 1 | 199 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/harsh | 2 | 200 | 7 | 193 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/smooth | 1 | 200 | 1 | 199 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/harsh | 1 | 200 | 1 | 199 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/harsh | 2 | 200 | 1 | 199 | 0 | 0 |
| expanded/rear-end-drift | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clean/realistic/smooth | 1 | 200 | 69 | 126 | 5 | 0 |
| expanded/rear-end-drift | clean/realistic/smooth | 2 | 200 | 49 | 124 | 27 | 0 |
| expanded/rear-end-drift | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clean/realistic/harsh | 1 | 200 | 74 | 124 | 2 | 0 |
| expanded/rear-end-drift | clean/realistic/harsh | 2 | 200 | 51 | 121 | 28 | 0 |
| expanded/rear-end-drift | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clean/oracle/smooth | 1 | 200 | 19 | 181 | 0 | 0 |
| expanded/rear-end-drift | clean/oracle/smooth | 2 | 200 | 41 | 157 | 2 | 0 |
| expanded/rear-end-drift | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clean/oracle/harsh | 1 | 200 | 18 | 182 | 0 | 0 |
| expanded/rear-end-drift | clean/oracle/harsh | 2 | 200 | 35 | 163 | 2 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/smooth | 1 | 200 | 32 | 160 | 8 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/smooth | 2 | 200 | 38 | 137 | 25 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/harsh | 1 | 200 | 58 | 140 | 2 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/harsh | 2 | 200 | 47 | 129 | 24 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/smooth | 1 | 200 | 3 | 197 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/smooth | 2 | 200 | 26 | 173 | 1 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/harsh | 1 | 200 | 14 | 186 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/harsh | 2 | 200 | 48 | 151 | 1 | 0 |
| expanded/rear-end-weave | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clean/realistic/smooth | 1 | 200 | 63 | 136 | 1 | 0 |
| expanded/rear-end-weave | clean/realistic/smooth | 2 | 200 | 51 | 121 | 28 | 0 |
| expanded/rear-end-weave | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clean/realistic/harsh | 1 | 200 | 54 | 144 | 2 | 0 |
| expanded/rear-end-weave | clean/realistic/harsh | 2 | 200 | 46 | 123 | 31 | 0 |
| expanded/rear-end-weave | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clean/oracle/smooth | 1 | 200 | 12 | 188 | 0 | 0 |
| expanded/rear-end-weave | clean/oracle/smooth | 2 | 200 | 40 | 156 | 4 | 0 |
| expanded/rear-end-weave | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clean/oracle/harsh | 1 | 200 | 16 | 184 | 0 | 0 |
| expanded/rear-end-weave | clean/oracle/harsh | 2 | 200 | 41 | 155 | 4 | 0 |
| expanded/red-light-speeding | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/smooth | 1 | 200 | 68 | 132 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/smooth | 2 | 200 | 51 | 149 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/harsh | 1 | 200 | 66 | 134 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/harsh | 2 | 200 | 64 | 136 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/smooth | 1 | 200 | 87 | 113 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/smooth | 2 | 200 | 80 | 120 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/harsh | 1 | 200 | 87 | 113 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/harsh | 2 | 200 | 77 | 123 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/smooth | 1 | 200 | 2 | 198 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/smooth | 2 | 200 | 3 | 197 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/harsh | 1 | 200 | 2 | 198 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/harsh | 2 | 200 | 9 | 191 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/smooth | 1 | 200 | 1 | 199 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/smooth | 2 | 200 | 4 | 196 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/harsh | 2 | 200 | 1 | 199 | 0 | 0 |

## Wrong-driver trials (first 50)

- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/harsh x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/harsh x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic/harsh x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/harsh x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
