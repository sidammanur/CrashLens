# Real-world measurement accuracy: av2

Commit `9dd5d33` · 2026-12-24T01:17:45+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset av2` · 3342 s

Sequences (25): 02678d04-cc9f-3148-9f95-1ba66347dff9, 02a00399-3857-444e-8db3-a8f58489c394, 04994d08-156c-3018-9717-ba0e29be8153, 05fa5048-f355-3274-b565-c0ddc547b315, 070bbf42-31d3-3aa9-aca4-c262afc9077d, 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2, 0b5142c1-420b-3fea-9e98-b87327ae22c6, 0b86f508-5df9-4a46-bc59-5b9536dbde9f, 0bae3b5e-417d-3b03-abaa-806b433233b8, 0c3bad78-9f1e-395d-a376-2eb7499229fd, 0fb7276f-ecb5-3e5b-87a8-cc74c709c715, 11ba4e81-c26f-3cd1-827d-b6913bcef64e, 15ec0778-826e-3ed7-9775-54fbf66997f4, 182ba3f7-b89a-36cc-ae40-32a341b0d3e9, 185d3943-dd15-397a-8b2e-69cd86628fb7, 19350c96-623d-4d77-af96-f8c23f00c358, 19f53e16-9f99-3035-9672-7e860f3b0048, 1da4a0aa-22ae-3958-856d-05303de1f576, 1f434d15-8745-3fba-9c3e-ccb026688397, 201fe83b-7dd7-38f4-9d26-7b4a668638a9, 20bcd747-ef60-391a-9f4a-ae99f049c260, 20d47f81-46e8-3adf-a0ca-564fbb5c599d, 20dd185d-b4eb-3024-a17a-b4e5d8b15b65, 214e388e-cbd7-3dde-a204-d2ec42298808, 22052525-4f85-3fe8-9d7d-000a9fffce36

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 25 | 1.09 | 12.8 | 4.49 | 0.910 (n=5048) | 0.629 |
| clean/realistic | 10 | 1.31 | 29.9 | 3.71 | 0.589 (n=2830) | 0.652 |
| clean/realistic_lowconf | 12 | 2.69 | 43.7 | 3.57 | 0.499 (n=2035) | 0.592 |

### Position error, clean/oracle (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 217 | 0.85 | 0.93 | 1.40 | 0.84 | 10.1 | 0.40 | 0.28 | 0.71 |
| 10-20 m | 2042 | 1.03 | 0.78 | 2.08 | 0.77 | 5.2 | 0.35 | 0.30 | 0.69 |
| 20-40 m | 5087 | 3.44 | 2.38 | 7.58 | 0.01 | 7.9 | 0.56 | 0.32 | 1.32 |
| 40+ m | 9364 | 14.65 | 9.39 | 35.01 | -9.58 | 15.3 | 1.75 | 0.93 | 4.51 |

### Position error, clean/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 143 | 1.18 | 1.04 | 1.73 | -0.87 | 12.6 | 0.57 | 0.49 | 1.30 |
| 10-20 m | 1108 | 2.60 | 2.12 | 5.44 | -2.54 | 14.1 | 1.09 | 0.88 | 2.20 |
| 20-40 m | 2541 | 12.32 | 11.84 | 22.73 | -12.20 | 45.0 | 2.46 | 2.08 | 4.97 |
| 40+ m | 4486 | 43.01 | 36.43 | 79.49 | -42.52 | 62.8 | 4.16 | 3.87 | 8.18 |

### Position error, clean/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 84 | 2.15 | 1.91 | 3.62 | -0.84 | 23.1 | 0.99 | 1.05 | 1.76 |
| 10-20 m | 886 | 7.25 | 5.67 | 11.86 | -0.31 | 35.6 | 2.13 | 1.70 | 4.99 |
| 20-40 m | 2252 | 15.03 | 14.64 | 24.95 | -9.89 | 53.1 | 2.71 | 1.82 | 5.42 |
| 40+ m | 3969 | 49.85 | 45.30 | 89.70 | -49.55 | 71.9 | 5.49 | 3.71 | 12.82 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 15ec0778-826e-3ed7-9775-54fbf66997f4/clean: too little of one of the lane lines is visible
- 201fe83b-7dd7-38f4-9d26-7b4a668638a9/clean: no lines in the lower half of the picture
- 20d47f81-46e8-3adf-a0ca-564fbb5c599d/clean: too little of one of the lane lines is visible

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 19350c96-623d-4d77-af96-f8c23f00c358 | realistic_lowconf | 11.27 | 228.0 | focal length 3249 px (true 1774 px); turns 77 degrees over the sequence |
| 201fe83b-7dd7-38f4-9d26-7b4a668638a9 | oracle | 11.13 | 260.6 | road texture/lines tracked on only 8% of steps; turns 54 degrees over the sequence |
| 0b86f508-5df9-4a46-bc59-5b9536dbde9f | realistic_lowconf | 5.73 | 54.9 | road texture/lines tracked on only 54% of steps; recovered camera height 3.22 m (true 1.73 m); focal length 1284 px (true 1778 px) |
| 20bcd747-ef60-391a-9f4a-ae99f049c260 | realistic_lowconf | 3.44 | 103.7 | recovered camera height 2.81 m (true 1.72 m); focal length 1284 px (true 1777 px); turns 102 degrees over the sequence |
| 04994d08-156c-3018-9717-ba0e29be8153 | realistic_lowconf | 2.92 | 55.4 | focal length 1284 px (true 1782 px) |
| 02a00399-3857-444e-8db3-a8f58489c394 | realistic_lowconf | 2.55 | 50.2 | recovered camera height 1.16 m (true 1.75 m); focal length 1288 px (true 1774 px); turns 90 degrees over the sequence |
| 1da4a0aa-22ae-3958-856d-05303de1f576 | realistic | 2.53 | 36.2 | recovered camera height 3.05 m (true 1.76 m); focal length 1284 px (true 1778 px) |
| 02678d04-cc9f-3148-9f95-1ba66347dff9 | realistic | 2.30 | 33.4 | focal length 1284 px (true 1781 px) |
| 0c3bad78-9f1e-395d-a376-2eb7499229fd | realistic | 2.04 | 51.3 | recovered camera height 1.09 m (true 1.84 m); focal length 2067 px (true 1775 px); turns 96 degrees over the sequence |
| 05fa5048-f355-3274-b565-c0ddc547b315 | realistic | 1.73 | 38.6 | recovered camera height 3.24 m (true 1.73 m); focal length 1284 px (true 1781 px) |
| 0fb7276f-ecb5-3e5b-87a8-cc74c709c715 | realistic_lowconf | 1.67 | 88.1 | recovered camera height 7.65 m (true 1.76 m); focal length 1284 px (true 1774 px) |
| 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2 | realistic | 1.66 | 51.5 | focal length 574 px (true 1782 px); turns 82 degrees over the sequence |
| 214e388e-cbd7-3dde-a204-d2ec42298808 | realistic_lowconf | 1.49 | 17.1 | recovered camera height 2.93 m (true 1.89 m); focal length 1284 px (true 1781 px) |
| 182ba3f7-b89a-36cc-ae40-32a341b0d3e9 | realistic_lowconf | 1.42 | 35.8 | recovered camera height 2.91 m (true 2.12 m); focal length 1284 px (true 1765 px) |
| 214e388e-cbd7-3dde-a204-d2ec42298808 | oracle | 1.37 | 14.6 | – |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | realistic | 1.18 | 9.7 | road texture/lines tracked on only 54% of steps; recovered camera height 2.48 m (true 1.80 m); focal length 1284 px (true 1782 px) |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | oracle | 1.16 | 10.2 | – |
| 02678d04-cc9f-3148-9f95-1ba66347dff9 | oracle | 1.12 | 16.5 | – |
| 182ba3f7-b89a-36cc-ae40-32a341b0d3e9 | oracle | 1.08 | 27.7 | – |
| 0b86f508-5df9-4a46-bc59-5b9536dbde9f | oracle | 1.05 | 7.5 | – |
| 02a00399-3857-444e-8db3-a8f58489c394 | oracle | 1.02 | 15.6 | turns 90 degrees over the sequence |
| 20dd185d-b4eb-3024-a17a-b4e5d8b15b65 | realistic | 1.00 | 17.9 | recovered camera height 2.23 m (true 1.66 m); focal length 1284 px (true 1781 px); turns 219 degrees over the sequence |
| 1da4a0aa-22ae-3958-856d-05303de1f576 | oracle | 0.93 | 13.1 | – |
| 1f434d15-8745-3fba-9c3e-ccb026688397 | realistic_lowconf | 0.85 | 30.3 | recovered camera height 3.97 m (true 1.63 m); focal length 1284 px (true 1781 px); turns 55 degrees over the sequence |
| 0bae3b5e-417d-3b03-abaa-806b433233b8 | oracle | 0.72 | 16.1 | turns 71 degrees over the sequence |
| 20dd185d-b4eb-3024-a17a-b4e5d8b15b65 | oracle | 0.70 | 14.6 | turns 219 degrees over the sequence |
| 0c3bad78-9f1e-395d-a376-2eb7499229fd | oracle | 0.66 | 14.8 | turns 96 degrees over the sequence |
| 15ec0778-826e-3ed7-9775-54fbf66997f4 | oracle | 0.64 | 13.7 | turns 95 degrees over the sequence |
| 20bcd747-ef60-391a-9f4a-ae99f049c260 | oracle | 0.62 | 13.8 | turns 102 degrees over the sequence |
| 04994d08-156c-3018-9717-ba0e29be8153 | oracle | 0.61 | 11.0 | – |
| 19350c96-623d-4d77-af96-f8c23f00c358 | oracle | 0.56 | 7.0 | turns 77 degrees over the sequence |
| 20d47f81-46e8-3adf-a0ca-564fbb5c599d | oracle | 0.55 | 6.9 | – |
| 1f434d15-8745-3fba-9c3e-ccb026688397 | oracle | 0.53 | 12.8 | turns 55 degrees over the sequence |
| 05fa5048-f355-3274-b565-c0ddc547b315 | oracle | 0.47 | 9.3 | – |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | oracle | 0.47 | 10.1 | – |
| 0bae3b5e-417d-3b03-abaa-806b433233b8 | realistic_lowconf | 0.46 | 15.5 | recovered camera height 2.76 m (true 1.79 m); focal length 1284 px (true 1776 px); turns 71 degrees over the sequence |
| 11ba4e81-c26f-3cd1-827d-b6913bcef64e | oracle | 0.40 | 22.6 | turns 92 degrees over the sequence |
| 185d3943-dd15-397a-8b2e-69cd86628fb7 | oracle | 0.35 | 12.2 | camera car mostly stopped (median speed under 2 m/s) |
| 22052525-4f85-3fe8-9d7d-000a9fffce36 | oracle | 0.34 | 13.4 | camera car mostly stopped (median speed under 2 m/s) |
| 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2 | oracle | 0.32 | 11.9 | turns 82 degrees over the sequence |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | realistic | 0.31 | 10.0 | focal length 1284 px (true 1775 px) |
| 22052525-4f85-3fe8-9d7d-000a9fffce36 | realistic_lowconf | 0.31 | 15.5 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 2.71 m (true 1.77 m); focal length 1284 px (true 1778 px) |
| 11ba4e81-c26f-3cd1-827d-b6913bcef64e | realistic | 0.26 | 12.0 | recovered camera height 4.35 m (true 1.81 m); focal length 1284 px (true 1763 px); turns 92 degrees over the sequence |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | oracle | 0.22 | 8.6 | camera car mostly stopped (median speed under 2 m/s) |
| 185d3943-dd15-397a-8b2e-69cd86628fb7 | realistic_lowconf | 0.21 | 4.9 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 2.57 m (true 1.74 m); focal length 1284 px (true 1774 px) |
| 0fb7276f-ecb5-3e5b-87a8-cc74c709c715 | oracle | 0.20 | 8.7 | – |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | realistic | 0.19 | 16.2 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 3.91 m (true 1.81 m); focal length 1284 px (true 1775 px) |
