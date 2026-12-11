# Real-world measurement accuracy: av2_hybridfinder

Commit `91a7461` (dirty) · 2026-12-11T20:07:49+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset av2 --variants clean --finder hybrid` · 857 s

Sequences (25): 02678d04-cc9f-3148-9f95-1ba66347dff9, 02a00399-3857-444e-8db3-a8f58489c394, 04994d08-156c-3018-9717-ba0e29be8153, 05fa5048-f355-3274-b565-c0ddc547b315, 070bbf42-31d3-3aa9-aca4-c262afc9077d, 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2, 0b5142c1-420b-3fea-9e98-b87327ae22c6, 0b86f508-5df9-4a46-bc59-5b9536dbde9f, 0bae3b5e-417d-3b03-abaa-806b433233b8, 0c3bad78-9f1e-395d-a376-2eb7499229fd, 0fb7276f-ecb5-3e5b-87a8-cc74c709c715, 11ba4e81-c26f-3cd1-827d-b6913bcef64e, 15ec0778-826e-3ed7-9775-54fbf66997f4, 182ba3f7-b89a-36cc-ae40-32a341b0d3e9, 185d3943-dd15-397a-8b2e-69cd86628fb7, 19350c96-623d-4d77-af96-f8c23f00c358, 19f53e16-9f99-3035-9672-7e860f3b0048, 1da4a0aa-22ae-3958-856d-05303de1f576, 1f434d15-8745-3fba-9c3e-ccb026688397, 201fe83b-7dd7-38f4-9d26-7b4a668638a9, 20bcd747-ef60-391a-9f4a-ae99f049c260, 20d47f81-46e8-3adf-a0ca-564fbb5c599d, 20dd185d-b4eb-3024-a17a-b4e5d8b15b65, 214e388e-cbd7-3dde-a204-d2ec42298808, 22052525-4f85-3fe8-9d7d-000a9fffce36

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 25 | 1.12 | 13.0 | 4.65 | 0.906 (n=5088) | 0.634 |
| clean/realistic | 7 | 1.79 | 38.9 | 3.88 | 0.646 (n=1920) | 0.650 |
| clean/realistic_lowconf | 15 | 1.85 | 25.0 | 3.46 | 0.523 (n=3000) | 0.623 |

### Position error, clean/oracle (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 219 | 0.86 | 0.93 | 1.39 | 0.84 | 10.1 | 0.40 | 0.28 | 0.71 |
| 10-20 m | 1980 | 1.01 | 0.78 | 2.07 | 0.73 | 5.1 | 0.34 | 0.30 | 0.69 |
| 20-40 m | 5198 | 3.50 | 2.41 | 7.53 | -0.08 | 8.1 | 0.56 | 0.34 | 1.30 |
| 40+ m | 9583 | 15.02 | 9.70 | 36.83 | -9.79 | 15.8 | 1.72 | 0.94 | 4.36 |

### Position error, clean/realistic (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 111 | 1.74 | 1.20 | 3.33 | 0.83 | 14.6 | 1.09 | 0.65 | 2.20 |
| 10-20 m | 597 | 2.70 | 1.66 | 7.31 | -1.99 | 10.0 | 0.93 | 0.97 | 1.54 |
| 20-40 m | 1802 | 9.90 | 7.61 | 20.60 | -6.29 | 23.5 | 1.87 | 1.21 | 4.49 |
| 40+ m | 2851 | 32.34 | 27.50 | 69.35 | -27.95 | 38.7 | 2.79 | 1.58 | 6.71 |

### Position error, clean/realistic_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 177 | 1.01 | 1.06 | 2.05 | 0.36 | 11.8 | 1.43 | 0.75 | 4.09 |
| 10-20 m | 1412 | 3.56 | 2.33 | 5.00 | -0.98 | 15.4 | 1.72 | 1.12 | 3.58 |
| 20-40 m | 2922 | 10.67 | 10.03 | 18.23 | -9.63 | 34.5 | 1.81 | 1.54 | 3.35 |
| 40+ m | 4958 | 41.98 | 34.04 | 81.17 | -40.40 | 57.9 | 4.99 | 4.04 | 10.10 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 15ec0778-826e-3ed7-9775-54fbf66997f4/clean: too little of one of the lane lines is visible
- 201fe83b-7dd7-38f4-9d26-7b4a668638a9/clean: no lines in the lower half of the picture
- 20bcd747-ef60-391a-9f4a-ae99f049c260/clean: the lines don't meet near the middle of the picture (not this lane)

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 182ba3f7-b89a-36cc-ae40-32a341b0d3e9 | realistic_lowconf | 12.58 | 279.0 | road texture/lines tracked on only 43% of steps; focal length 1284 px (true 1765 px) |
| 201fe83b-7dd7-38f4-9d26-7b4a668638a9 | oracle | 12.08 | 198.4 | road texture/lines tracked on only 8% of steps; turns 54 degrees over the sequence |
| 02678d04-cc9f-3148-9f95-1ba66347dff9 | realistic | 3.84 | 59.4 | recovered camera height 2.48 m (true 1.89 m); focal length 1284 px (true 1781 px) |
| 0b86f508-5df9-4a46-bc59-5b9536dbde9f | realistic_lowconf | 3.35 | 32.6 | recovered camera height 3.28 m (true 1.73 m); focal length 1284 px (true 1778 px) |
| 20d47f81-46e8-3adf-a0ca-564fbb5c599d | realistic_lowconf | 2.46 | 51.4 | recovered camera height 5.33 m (true 1.61 m); focal length 1284 px (true 1779 px) |
| 1da4a0aa-22ae-3958-856d-05303de1f576 | realistic | 2.34 | 36.9 | recovered camera height 3.21 m (true 1.76 m); focal length 1284 px (true 1778 px) |
| 05fa5048-f355-3274-b565-c0ddc547b315 | realistic | 2.27 | 50.2 | recovered camera height 1.39 m (true 1.73 m); focal length 1302 px (true 1781 px) |
| 0c3bad78-9f1e-395d-a376-2eb7499229fd | realistic | 2.01 | 52.3 | recovered camera height 1.13 m (true 1.84 m); focal length 1255 px (true 1775 px); turns 96 degrees over the sequence |
| 19350c96-623d-4d77-af96-f8c23f00c358 | realistic_lowconf | 1.79 | 40.9 | recovered camera height 1.29 m (true 1.70 m); focal length 1250 px (true 1774 px); turns 77 degrees over the sequence |
| 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2 | realistic_lowconf | 1.57 | 48.5 | recovered camera height 1.00 m (true 1.73 m); turns 82 degrees over the sequence |
| 214e388e-cbd7-3dde-a204-d2ec42298808 | realistic_lowconf | 1.51 | 20.6 | focal length 1309 px (true 1781 px) |
| 214e388e-cbd7-3dde-a204-d2ec42298808 | oracle | 1.48 | 16.6 | – |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | realistic | 1.25 | 12.7 | focal length 1284 px (true 1782 px) |
| 02678d04-cc9f-3148-9f95-1ba66347dff9 | oracle | 1.14 | 16.1 | – |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | oracle | 1.09 | 10.0 | – |
| 182ba3f7-b89a-36cc-ae40-32a341b0d3e9 | oracle | 1.08 | 28.7 | – |
| 02a00399-3857-444e-8db3-a8f58489c394 | oracle | 1.03 | 16.8 | turns 90 degrees over the sequence |
| 1da4a0aa-22ae-3958-856d-05303de1f576 | oracle | 0.92 | 12.7 | – |
| 02a00399-3857-444e-8db3-a8f58489c394 | realistic_lowconf | 0.90 | 17.7 | focal length 1331 px (true 1774 px); turns 90 degrees over the sequence |
| 0b86f508-5df9-4a46-bc59-5b9536dbde9f | oracle | 0.87 | 5.7 | – |
| 0fb7276f-ecb5-3e5b-87a8-cc74c709c715 | realistic_lowconf | 0.80 | 39.7 | recovered camera height 3.59 m (true 1.76 m); focal length 1284 px (true 1774 px) |
| 20dd185d-b4eb-3024-a17a-b4e5d8b15b65 | realistic_lowconf | 0.79 | 15.2 | focal length 1284 px (true 1781 px); turns 219 degrees over the sequence |
| 20dd185d-b4eb-3024-a17a-b4e5d8b15b65 | oracle | 0.68 | 13.7 | turns 219 degrees over the sequence |
| 04994d08-156c-3018-9717-ba0e29be8153 | oracle | 0.67 | 12.5 | – |
| 0bae3b5e-417d-3b03-abaa-806b433233b8 | oracle | 0.66 | 16.7 | turns 71 degrees over the sequence |
| 0c3bad78-9f1e-395d-a376-2eb7499229fd | oracle | 0.62 | 13.8 | turns 96 degrees over the sequence |
| 20bcd747-ef60-391a-9f4a-ae99f049c260 | oracle | 0.60 | 12.8 | turns 102 degrees over the sequence |
| 15ec0778-826e-3ed7-9775-54fbf66997f4 | oracle | 0.58 | 13.4 | turns 95 degrees over the sequence |
| 185d3943-dd15-397a-8b2e-69cd86628fb7 | realistic_lowconf | 0.57 | 19.9 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 3.86 m (true 1.74 m); focal length 1284 px (true 1774 px) |
| 19350c96-623d-4d77-af96-f8c23f00c358 | oracle | 0.56 | 7.6 | turns 77 degrees over the sequence |
| 20d47f81-46e8-3adf-a0ca-564fbb5c599d | oracle | 0.54 | 7.7 | – |
| 1f434d15-8745-3fba-9c3e-ccb026688397 | oracle | 0.51 | 13.1 | turns 55 degrees over the sequence |
| 11ba4e81-c26f-3cd1-827d-b6913bcef64e | realistic_lowconf | 0.49 | 26.6 | recovered camera height 3.80 m (true 1.81 m); focal length 1284 px (true 1763 px); turns 92 degrees over the sequence |
| 11ba4e81-c26f-3cd1-827d-b6913bcef64e | oracle | 0.47 | 23.3 | turns 92 degrees over the sequence |
| 1f434d15-8745-3fba-9c3e-ccb026688397 | realistic_lowconf | 0.46 | 16.5 | recovered camera height 3.64 m (true 1.63 m); focal length 1284 px (true 1781 px); turns 55 degrees over the sequence |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | oracle | 0.45 | 10.3 | – |
| 05fa5048-f355-3274-b565-c0ddc547b315 | oracle | 0.43 | 8.1 | – |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | realistic | 0.40 | 11.9 | recovered camera height 1.37 m (true 1.77 m); focal length 2262 px (true 1775 px) |
| 0bae3b5e-417d-3b03-abaa-806b433233b8 | realistic | 0.40 | 8.8 | recovered camera height 2.77 m (true 1.79 m); focal length 1284 px (true 1776 px); turns 71 degrees over the sequence |
| 22052525-4f85-3fe8-9d7d-000a9fffce36 | realistic_lowconf | 0.39 | 17.5 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 2.79 m (true 1.77 m); focal length 1284 px (true 1778 px) |
| 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2 | oracle | 0.38 | 10.0 | turns 82 degrees over the sequence |
| 185d3943-dd15-397a-8b2e-69cd86628fb7 | oracle | 0.36 | 11.5 | camera car mostly stopped (median speed under 2 m/s) |
| 22052525-4f85-3fe8-9d7d-000a9fffce36 | oracle | 0.34 | 14.2 | camera car mostly stopped (median speed under 2 m/s) |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | oracle | 0.22 | 9.8 | camera car mostly stopped (median speed under 2 m/s) |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | realistic_lowconf | 0.19 | 22.0 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 2.94 m (true 1.81 m); focal length 1284 px (true 1775 px) |
| 0fb7276f-ecb5-3e5b-87a8-cc74c709c715 | oracle | 0.19 | 7.4 | – |
| 04994d08-156c-3018-9717-ba0e29be8153 | realistic_lowconf | 0.16 | 2.7 | focal length 1284 px (true 1782 px) |
