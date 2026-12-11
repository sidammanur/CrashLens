# Fault layer under real-world measurement error

Commit `b4c0ee2` · 2026-12-11T19:19:39+00:00 · Apple M5 · `python scripts/eval_fault_noise.py --pairs /Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json` · 50 s

Noise measured on KITTI (/Users/agsiddharth/PycharmProjects/CrashLens/backend/data/eval_real/kitti_test_1229a02/pairs.json); 200 trials per sample and level, seed 1.
Scale = multiple of the measured error (0 = the reconstruction as is).

| Noise model | Scale | Trials | Correct | Abstained | Wrong driver | Right driver, wrong rule |
|---|---|---|---|---|---|---|
| clean/realistic | 0 | 3 | 1.000 | 0.000 | 0.000 | 0.000 |
| clean/realistic | 0.5 | 600 | 0.680 | 0.315 | 0.005 | 0.000 |
| clean/realistic | 1 | 600 | 0.590 | 0.395 | 0.015 | 0.000 |
| clean/realistic | 1.5 | 600 | 0.522 | 0.455 | 0.023 | 0.000 |
| clean/realistic | 2 | 600 | 0.448 | 0.487 | 0.065 | 0.000 |
| clean/oracle | 0 | 3 | 1.000 | 0.000 | 0.000 | 0.000 |
| clean/oracle | 0.5 | 600 | 0.788 | 0.212 | 0.000 | 0.000 |
| clean/oracle | 1 | 600 | 0.727 | 0.272 | 0.002 | 0.000 |
| clean/oracle | 1.5 | 600 | 0.695 | 0.302 | 0.003 | 0.000 |
| clean/oracle | 2 | 600 | 0.660 | 0.333 | 0.007 | 0.000 |

## Per sample

| Sample | Model | Scale | Trials | Correct | Abstained | Wrong driver | Wrong rule |
|---|---|---|---|---|---|---|---|
| left-turn | clean/realistic | 0 | 1 | 1 | 0 | 0 | 0 |
| left-turn | clean/realistic | 0.5 | 200 | 27 | 173 | 0 | 0 |
| left-turn | clean/realistic | 1 | 200 | 12 | 188 | 0 | 0 |
| left-turn | clean/realistic | 1.5 | 200 | 14 | 186 | 0 | 0 |
| left-turn | clean/realistic | 2 | 200 | 12 | 188 | 0 | 0 |
| left-turn | clean/oracle | 0 | 1 | 1 | 0 | 0 | 0 |
| left-turn | clean/oracle | 0.5 | 200 | 74 | 126 | 0 | 0 |
| left-turn | clean/oracle | 1 | 200 | 47 | 153 | 0 | 0 |
| left-turn | clean/oracle | 1.5 | 200 | 38 | 162 | 0 | 0 |
| left-turn | clean/oracle | 2 | 200 | 23 | 177 | 0 | 0 |
| red-light | clean/realistic | 0 | 1 | 1 | 0 | 0 | 0 |
| red-light | clean/realistic | 0.5 | 200 | 199 | 1 | 0 | 0 |
| red-light | clean/realistic | 1 | 200 | 179 | 21 | 0 | 0 |
| red-light | clean/realistic | 1.5 | 200 | 168 | 32 | 0 | 0 |
| red-light | clean/realistic | 2 | 200 | 145 | 55 | 0 | 0 |
| red-light | clean/oracle | 0 | 1 | 1 | 0 | 0 | 0 |
| red-light | clean/oracle | 0.5 | 200 | 200 | 0 | 0 | 0 |
| red-light | clean/oracle | 1 | 200 | 200 | 0 | 0 | 0 |
| red-light | clean/oracle | 1.5 | 200 | 199 | 1 | 0 | 0 |
| red-light | clean/oracle | 2 | 200 | 194 | 6 | 0 | 0 |
| rear-end | clean/realistic | 0 | 1 | 1 | 0 | 0 | 0 |
| rear-end | clean/realistic | 0.5 | 200 | 182 | 15 | 3 | 0 |
| rear-end | clean/realistic | 1 | 200 | 163 | 28 | 9 | 0 |
| rear-end | clean/realistic | 1.5 | 200 | 131 | 55 | 14 | 0 |
| rear-end | clean/realistic | 2 | 200 | 112 | 49 | 39 | 0 |
| rear-end | clean/oracle | 0 | 1 | 1 | 0 | 0 | 0 |
| rear-end | clean/oracle | 0.5 | 200 | 199 | 1 | 0 | 0 |
| rear-end | clean/oracle | 1 | 200 | 189 | 10 | 1 | 0 |
| rear-end | clean/oracle | 1.5 | 200 | 180 | 18 | 2 | 0 |
| rear-end | clean/oracle | 2 | 200 | 179 | 17 | 4 | 0 |

## Wrong-driver trials (first 50)

- rear-end clean/realistic x0.5: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x0.5: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x0.5: split {'A': 0.2285714285714286, 'B': 0.7714285714285714}, fired [('unsafe_speed', 'A', 0.16), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1: split {'A': 0.05448717948717948, 'B': 0.9455128205128205}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1: split {'A': 0.2285714285714286, 'B': 0.7714285714285714}, fired [('unsafe_speed', 'A', 0.16), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1: split {'A': 0.05448717948717948, 'B': 0.9455128205128205}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1.5: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x1.5: split {'A': 0.05448717948717948, 'B': 0.9455128205128205}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1.5: split {'A': 0.2285714285714286, 'B': 0.7714285714285714}, fired [('unsafe_speed', 'A', 0.16), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1.5: split {'A': 0.2523364485981308, 'B': 0.7476635514018692}, fired [('unsafe_speed', 'A', 0.148), ('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x1.5: split {'A': 0.05448717948717948, 'B': 0.9455128205128205}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1.5: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1.5: split {'A': 0.09604519774011297, 'B': 0.903954802259887}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x1.5: split {'A': 0.48632218844984804, 'B': 0.5136778115501519}, fired [('follow_too_close', 'A', 0.64), ('unsafe_lane_change', 'B', 0.54), ('unsafe_speed', 'B', 0.136)]
- rear-end clean/realistic x1.5: split {'A': 0.05448717948717948, 'B': 0.9455128205128205}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1.5: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1.5: split {'A': 0.2, 'B': 0.8}, fired [('unsafe_speed', 'A', 0.16), ('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x1.5: split {'A': 0.05448717948717948, 'B': 0.9455128205128205}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1.5: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x1.5: split {'A': 0.09604519774011297, 'B': 0.903954802259887}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.11940298507462686, 'B': 0.8805970149253731}, fired [('unsafe_speed', 'A', 0.16), ('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x2: split {'A': 0.05448717948717948, 'B': 0.9455128205128205}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x2: split {'A': 0.2, 'B': 0.8}, fired [('unsafe_speed', 'A', 0.16), ('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.09604519774011297, 'B': 0.903954802259887}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.1717171717171717, 'B': 0.8282828282828283}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.328)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x2: split {'A': 0.2, 'B': 0.8}, fired [('unsafe_speed', 'A', 0.16), ('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('follow_too_close', 'B', 0.544)]
- rear-end clean/realistic x2: split {'A': 0.06204379562043796, 'B': 0.9379562043795621}, fired [('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.328), ('unsafe_lane_change', 'B', 0.54), ('unsafe_speed', 'B', 0.16)]
- rear-end clean/realistic x2: split {'A': 0.2285714285714286, 'B': 0.7714285714285714}, fired [('unsafe_speed', 'A', 0.16), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x2: split {'A': 0.26267281105990786, 'B': 0.7373271889400921}, fired [('unsafe_speed', 'A', 0.16), ('failed_to_avoid', 'A', 0.068), ('follow_too_close', 'B', 0.64)]
- rear-end clean/realistic x2: split {'A': 0.12861736334405144, 'B': 0.8713826366559485}, fired [('unsafe_speed', 'A', 0.16), ('follow_too_close', 'B', 0.544), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x2: split {'A': 0.11940298507462686, 'B': 0.8805970149253731}, fired [('unsafe_speed', 'A', 0.16), ('follow_too_close', 'B', 0.64), ('unsafe_lane_change', 'B', 0.54)]
- rear-end clean/realistic x2: split {'A': 0.0, 'B': 1.0}, fired [('unsafe_lane_change', 'B', 0.54)]
