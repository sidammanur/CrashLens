# Fault layer under real-world measurement error

Commit `b41fbdd` · 2026-12-11T21:32:25+00:00 · Apple M5 · `python scripts/eval_fault_noise.py --pairs /Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json --scales 0,1,2 --trials 200` · 793 s

Noise measured on KITTI (/Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json); 200 trials per sample and level, seed 1.
Scale = multiple of the measured error (0 = the reconstruction as is).

| Scenarios | Noise model | Scale | Trials | Correct | Abstained | Wrong driver | Right driver, wrong rule |
|---|---|---|---|---|---|---|---|
| all (16) | clean/realistic/smooth | 0 | 16 | 0.188 | 0.812 | 0.000 | 0.000 |
| all (16) | clean/realistic/smooth | 1 | 3200 | 0.158 | 0.817 | 0.026 | 0.000 |
| all (16) | clean/realistic/smooth | 2 | 3200 | 0.165 | 0.777 | 0.058 | 0.000 |
| all (16) | clean/realistic/harsh | 0 | 16 | 0.188 | 0.812 | 0.000 | 0.000 |
| all (16) | clean/realistic/harsh | 1 | 3200 | 0.156 | 0.809 | 0.036 | 0.000 |
| all (16) | clean/realistic/harsh | 2 | 3200 | 0.156 | 0.788 | 0.057 | 0.000 |
| all (16) | clean/oracle/smooth | 0 | 16 | 0.188 | 0.812 | 0.000 | 0.000 |
| all (16) | clean/oracle/smooth | 1 | 3200 | 0.162 | 0.836 | 0.002 | 0.000 |
| all (16) | clean/oracle/smooth | 2 | 3200 | 0.157 | 0.818 | 0.024 | 0.000 |
| all (16) | clean/oracle/harsh | 0 | 16 | 0.188 | 0.812 | 0.000 | 0.000 |
| all (16) | clean/oracle/harsh | 1 | 3200 | 0.163 | 0.834 | 0.003 | 0.000 |
| all (16) | clean/oracle/harsh | 2 | 3200 | 0.165 | 0.806 | 0.029 | 0.000 |
| auto-selected (12) | clean/realistic/smooth | 0 | 12 | 0.167 | 0.833 | 0.000 | 0.000 |
| auto-selected (12) | clean/realistic/smooth | 1 | 2400 | 0.127 | 0.849 | 0.025 | 0.000 |
| auto-selected (12) | clean/realistic/smooth | 2 | 2400 | 0.137 | 0.810 | 0.053 | 0.000 |
| auto-selected (12) | clean/realistic/harsh | 0 | 12 | 0.167 | 0.833 | 0.000 | 0.000 |
| auto-selected (12) | clean/realistic/harsh | 1 | 2400 | 0.124 | 0.845 | 0.030 | 0.000 |
| auto-selected (12) | clean/realistic/harsh | 2 | 2400 | 0.124 | 0.820 | 0.056 | 0.000 |
| auto-selected (12) | clean/oracle/smooth | 0 | 12 | 0.167 | 0.833 | 0.000 | 0.000 |
| auto-selected (12) | clean/oracle/smooth | 1 | 2400 | 0.133 | 0.865 | 0.002 | 0.000 |
| auto-selected (12) | clean/oracle/smooth | 2 | 2400 | 0.126 | 0.852 | 0.022 | 0.000 |
| auto-selected (12) | clean/oracle/harsh | 0 | 12 | 0.167 | 0.833 | 0.000 | 0.000 |
| auto-selected (12) | clean/oracle/harsh | 1 | 2400 | 0.135 | 0.863 | 0.003 | 0.000 |
| auto-selected (12) | clean/oracle/harsh | 2 | 2400 | 0.137 | 0.838 | 0.025 | 0.000 |
| tapped (4) | clean/realistic/smooth | 0 | 4 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | clean/realistic/smooth | 1 | 800 | 0.250 | 0.720 | 0.030 | 0.000 |
| tapped (4) | clean/realistic/smooth | 2 | 800 | 0.250 | 0.679 | 0.071 | 0.000 |
| tapped (4) | clean/realistic/harsh | 0 | 4 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | clean/realistic/harsh | 1 | 800 | 0.250 | 0.699 | 0.051 | 0.000 |
| tapped (4) | clean/realistic/harsh | 2 | 800 | 0.250 | 0.693 | 0.058 | 0.000 |
| tapped (4) | clean/oracle/smooth | 0 | 4 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | clean/oracle/smooth | 1 | 800 | 0.250 | 0.749 | 0.001 | 0.000 |
| tapped (4) | clean/oracle/smooth | 2 | 800 | 0.250 | 0.718 | 0.033 | 0.000 |
| tapped (4) | clean/oracle/harsh | 0 | 4 | 0.250 | 0.750 | 0.000 | 0.000 |
| tapped (4) | clean/oracle/harsh | 1 | 800 | 0.250 | 0.746 | 0.004 | 0.000 |
| tapped (4) | clean/oracle/harsh | 2 | 800 | 0.250 | 0.708 | 0.043 | 0.000 |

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
| rear-end | clean/realistic/smooth | 1 | 200 | 0 | 187 | 13 | 0 |
| rear-end | clean/realistic/smooth | 2 | 200 | 0 | 162 | 38 | 0 |
| rear-end | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| rear-end | clean/realistic/harsh | 1 | 200 | 0 | 180 | 20 | 0 |
| rear-end | clean/realistic/harsh | 2 | 200 | 0 | 166 | 34 | 0 |
| rear-end | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| rear-end | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| rear-end | clean/oracle/smooth | 2 | 200 | 0 | 188 | 12 | 0 |
| rear-end | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| rear-end | clean/oracle/harsh | 1 | 200 | 0 | 198 | 2 | 0 |
| rear-end | clean/oracle/harsh | 2 | 200 | 0 | 187 | 13 | 0 |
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
| expanded/cut-in | clean/realistic/smooth | 1 | 200 | 35 | 165 | 0 | 0 |
| expanded/cut-in | clean/realistic/smooth | 2 | 200 | 54 | 146 | 0 | 0 |
| expanded/cut-in | clean/realistic/harsh | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/cut-in | clean/realistic/harsh | 1 | 200 | 45 | 155 | 0 | 0 |
| expanded/cut-in | clean/realistic/harsh | 2 | 200 | 38 | 162 | 0 | 0 |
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
| expanded/lane-change-camera-car | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/realistic/harsh | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/lane-change-camera-car | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/oracle/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/lane-change-camera-car | clean/oracle/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/lane-change-camera-car | clean/oracle/harsh | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-camera-car | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-camera-car | clean/realistic/smooth | 1 | 200 | 0 | 176 | 24 | 0 |
| expanded/left-turn-camera-car | clean/realistic/smooth | 2 | 200 | 0 | 143 | 57 | 0 |
| expanded/left-turn-camera-car | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-camera-car | clean/realistic/harsh | 1 | 200 | 0 | 159 | 41 | 0 |
| expanded/left-turn-camera-car | clean/realistic/harsh | 2 | 200 | 0 | 154 | 46 | 0 |
| expanded/left-turn-camera-car | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-camera-car | clean/oracle/smooth | 1 | 200 | 0 | 199 | 1 | 0 |
| expanded/left-turn-camera-car | clean/oracle/smooth | 2 | 200 | 0 | 174 | 26 | 0 |
| expanded/left-turn-camera-car | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-camera-car | clean/oracle/harsh | 1 | 200 | 0 | 197 | 3 | 0 |
| expanded/left-turn-camera-car | clean/oracle/harsh | 2 | 200 | 0 | 166 | 34 | 0 |
| expanded/left-turn-late | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/smooth | 1 | 200 | 3 | 197 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/smooth | 2 | 200 | 4 | 196 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/harsh | 1 | 200 | 5 | 195 | 0 | 0 |
| expanded/left-turn-late | clean/realistic/harsh | 2 | 200 | 5 | 195 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/harsh | 1 | 200 | 2 | 198 | 0 | 0 |
| expanded/left-turn-late | clean/oracle/harsh | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-drift | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clean/realistic/smooth | 1 | 200 | 0 | 179 | 21 | 0 |
| expanded/rear-end-drift | clean/realistic/smooth | 2 | 200 | 0 | 163 | 37 | 0 |
| expanded/rear-end-drift | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clean/realistic/harsh | 1 | 200 | 0 | 174 | 26 | 0 |
| expanded/rear-end-drift | clean/realistic/harsh | 2 | 200 | 0 | 163 | 37 | 0 |
| expanded/rear-end-drift | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clean/oracle/smooth | 1 | 200 | 0 | 198 | 2 | 0 |
| expanded/rear-end-drift | clean/oracle/smooth | 2 | 200 | 0 | 188 | 12 | 0 |
| expanded/rear-end-drift | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-drift | clean/oracle/harsh | 1 | 200 | 0 | 198 | 2 | 0 |
| expanded/rear-end-drift | clean/oracle/harsh | 2 | 200 | 0 | 181 | 19 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/smooth | 1 | 200 | 0 | 191 | 9 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/smooth | 2 | 200 | 0 | 177 | 23 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/harsh | 1 | 200 | 0 | 192 | 8 | 0 |
| expanded/rear-end-longer-gap | clean/realistic/harsh | 2 | 200 | 0 | 170 | 30 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/smooth | 2 | 200 | 0 | 189 | 11 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/rear-end-longer-gap | clean/oracle/harsh | 2 | 200 | 0 | 195 | 5 | 0 |
| expanded/rear-end-weave | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clean/realistic/smooth | 1 | 200 | 0 | 184 | 16 | 0 |
| expanded/rear-end-weave | clean/realistic/smooth | 2 | 200 | 0 | 170 | 30 | 0 |
| expanded/rear-end-weave | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clean/realistic/harsh | 1 | 200 | 0 | 181 | 19 | 0 |
| expanded/rear-end-weave | clean/realistic/harsh | 2 | 200 | 0 | 166 | 34 | 0 |
| expanded/rear-end-weave | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clean/oracle/smooth | 1 | 200 | 0 | 197 | 3 | 0 |
| expanded/rear-end-weave | clean/oracle/smooth | 2 | 200 | 0 | 183 | 17 | 0 |
| expanded/rear-end-weave | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/rear-end-weave | clean/oracle/harsh | 1 | 200 | 0 | 198 | 2 | 0 |
| expanded/rear-end-weave | clean/oracle/harsh | 2 | 200 | 0 | 178 | 22 | 0 |
| expanded/red-light-camera-car | clean/realistic/smooth | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic/smooth | 2 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic/harsh | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic/harsh | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/realistic/harsh | 2 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/oracle/smooth | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/oracle/smooth | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/oracle/smooth | 2 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/oracle/harsh | 0 | 1 | 1 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/oracle/harsh | 1 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-camera-car | clean/oracle/harsh | 2 | 200 | 200 | 0 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/smooth | 1 | 200 | 62 | 138 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/smooth | 2 | 200 | 61 | 139 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/harsh | 1 | 200 | 54 | 146 | 0 | 0 |
| expanded/red-light-speeding | clean/realistic/harsh | 2 | 200 | 52 | 148 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/smooth | 1 | 200 | 93 | 107 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/smooth | 2 | 200 | 78 | 122 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/harsh | 1 | 200 | 92 | 108 | 0 | 0 |
| expanded/red-light-speeding | clean/oracle/harsh | 2 | 200 | 91 | 109 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/realistic/harsh | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/stop-sign-rolling | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/oracle/smooth | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/stop-sign-rolling | clean/oracle/harsh | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/stop-sign-rolling | clean/oracle/harsh | 2 | 200 | 0 | 200 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/smooth | 1 | 200 | 4 | 196 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/smooth | 2 | 200 | 4 | 196 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/harsh | 1 | 200 | 3 | 197 | 0 | 0 |
| expanded/turn-barely-crosses | clean/realistic/harsh | 2 | 200 | 1 | 199 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/smooth | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/smooth | 1 | 200 | 0 | 200 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/smooth | 2 | 200 | 3 | 197 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/harsh | 0 | 1 | 0 | 1 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/harsh | 1 | 200 | 1 | 199 | 0 | 0 |
| expanded/turn-barely-crosses | clean/oracle/harsh | 2 | 200 | 3 | 197 | 0 | 0 |

## Wrong-driver trials (first 50)

- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic/smooth x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
