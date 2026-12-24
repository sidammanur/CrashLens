# Real-world measurement accuracy: av2_ideal_jitter3

Commit `9dd5d33` · 2026-12-24T02:13:32+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset av2 --calibration ideal --variants clean --click-jitter 3` · 438 s

Sequences (25): 02678d04-cc9f-3148-9f95-1ba66347dff9, 02a00399-3857-444e-8db3-a8f58489c394, 04994d08-156c-3018-9717-ba0e29be8153, 05fa5048-f355-3274-b565-c0ddc547b315, 070bbf42-31d3-3aa9-aca4-c262afc9077d, 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2, 0b5142c1-420b-3fea-9e98-b87327ae22c6, 0b86f508-5df9-4a46-bc59-5b9536dbde9f, 0bae3b5e-417d-3b03-abaa-806b433233b8, 0c3bad78-9f1e-395d-a376-2eb7499229fd, 0fb7276f-ecb5-3e5b-87a8-cc74c709c715, 11ba4e81-c26f-3cd1-827d-b6913bcef64e, 15ec0778-826e-3ed7-9775-54fbf66997f4, 182ba3f7-b89a-36cc-ae40-32a341b0d3e9, 185d3943-dd15-397a-8b2e-69cd86628fb7, 19350c96-623d-4d77-af96-f8c23f00c358, 19f53e16-9f99-3035-9672-7e860f3b0048, 1da4a0aa-22ae-3958-856d-05303de1f576, 1f434d15-8745-3fba-9c3e-ccb026688397, 201fe83b-7dd7-38f4-9d26-7b4a668638a9, 20bcd747-ef60-391a-9f4a-ae99f049c260, 20d47f81-46e8-3adf-a0ca-564fbb5c599d, 20dd185d-b4eb-3024-a17a-b4e5d8b15b65, 214e388e-cbd7-3dde-a204-d2ec42298808, 22052525-4f85-3fe8-9d7d-000a9fffce36

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/ideal_lowconf | 10 | 1.38 | 30.7 | 4.09 | 0.558 (n=754) | 0.541 |
| clean/ideal | 12 | 0.77 | 16.9 | 3.98 | 0.752 (n=4153) | 0.643 |

### Position error, clean/ideal_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 42 | 0.76 | 0.73 | 0.86 | -0.73 | 8.7 | 0.62 | 0.62 | 0.64 |
| 10-20 m | 420 | 3.53 | 2.96 | 6.61 | -2.82 | 18.1 | 0.95 | 0.66 | 2.43 |
| 20-40 m | 1327 | 9.19 | 7.78 | 15.76 | -6.09 | 27.1 | 2.13 | 1.45 | 4.69 |
| 40+ m | 2591 | 27.78 | 22.88 | 55.54 | -27.14 | 37.9 | 5.51 | 4.25 | 12.20 |

### Position error, clean/ideal (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 169 | 0.51 | 0.39 | 1.10 | -0.40 | 4.5 | 0.61 | 0.50 | 1.24 |
| 10-20 m | 1608 | 1.94 | 1.80 | 3.63 | -1.71 | 12.3 | 0.74 | 0.59 | 1.65 |
| 20-40 m | 3570 | 6.49 | 5.67 | 11.67 | -2.60 | 19.7 | 1.70 | 0.80 | 4.78 |
| 40+ m | 4823 | 20.32 | 14.92 | 44.28 | -16.14 | 27.2 | 2.46 | 1.25 | 6.62 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2/clean: the car is in an intersection at this frame
- 1f434d15-8745-3fba-9c3e-ccb026688397/clean: the lane's lines don't come into view near the camera
- 201fe83b-7dd7-38f4-9d26-7b4a668638a9/clean: the lane's lines don't come into view near the camera

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 05fa5048-f355-3274-b565-c0ddc547b315 | ideal_lowconf | 2.78 | 62.9 | road texture/lines tracked on only 52% of steps; recovered camera height 1.03 m (true 1.73 m); focal length 1287 px (true 1781 px) |
| 15ec0778-826e-3ed7-9775-54fbf66997f4 | ideal_lowconf | 1.89 | 51.9 | recovered camera height 1.01 m (true 1.69 m); focal length 1285 px (true 1763 px); turns 95 degrees over the sequence |
| 0c3bad78-9f1e-395d-a376-2eb7499229fd | ideal_lowconf | 1.85 | 47.7 | recovered camera height 1.41 m (true 1.84 m); focal length 943 px (true 1775 px); turns 96 degrees over the sequence |
| 20d47f81-46e8-3adf-a0ca-564fbb5c599d | ideal_lowconf | 1.71 | 33.5 | focal length 1331 px (true 1779 px) |
| 0b86f508-5df9-4a46-bc59-5b9536dbde9f | ideal | 1.66 | 16.2 | focal length 1284 px (true 1778 px) |
| 214e388e-cbd7-3dde-a204-d2ec42298808 | ideal_lowconf | 1.45 | 18.6 | recovered camera height 1.01 m (true 1.89 m); focal length 3183 px (true 1781 px) |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | ideal | 1.32 | 13.9 | focal length 1284 px (true 1782 px) |
| 02678d04-cc9f-3148-9f95-1ba66347dff9 | ideal_lowconf | 1.30 | 15.3 | focal length 1284 px (true 1781 px) |
| 1da4a0aa-22ae-3958-856d-05303de1f576 | ideal | 1.09 | 13.9 | focal length 1284 px (true 1778 px) |
| 02a00399-3857-444e-8db3-a8f58489c394 | ideal | 1.04 | 21.9 | focal length 1270 px (true 1774 px); turns 90 degrees over the sequence |
| 19350c96-623d-4d77-af96-f8c23f00c358 | ideal_lowconf | 0.98 | 19.6 | focal length 1284 px (true 1774 px); turns 77 degrees over the sequence |
| 04994d08-156c-3018-9717-ba0e29be8153 | ideal | 0.96 | 18.5 | focal length 1284 px (true 1782 px) |
| 20bcd747-ef60-391a-9f4a-ae99f049c260 | ideal_lowconf | 0.82 | 26.8 | focal length 1284 px (true 1777 px); turns 102 degrees over the sequence |
| 182ba3f7-b89a-36cc-ae40-32a341b0d3e9 | ideal | 0.71 | 18.6 | recovered camera height 1.82 m (true 2.12 m); focal length 1284 px (true 1765 px) |
| 20dd185d-b4eb-3024-a17a-b4e5d8b15b65 | ideal | 0.60 | 12.0 | recovered camera height 1.99 m (true 1.66 m); focal length 1284 px (true 1781 px); turns 219 degrees over the sequence |
| 0fb7276f-ecb5-3e5b-87a8-cc74c709c715 | ideal_lowconf | 0.51 | 26.0 | focal length 1284 px (true 1774 px) |
| 185d3943-dd15-397a-8b2e-69cd86628fb7 | ideal | 0.51 | 23.9 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1774 px) |
| 22052525-4f85-3fe8-9d7d-000a9fffce36 | ideal | 0.46 | 17.1 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1778 px) |
| 0bae3b5e-417d-3b03-abaa-806b433233b8 | ideal_lowconf | 0.45 | 16.2 | recovered camera height 2.20 m (true 1.79 m); focal length 1284 px (true 1776 px); turns 71 degrees over the sequence |
| 11ba4e81-c26f-3cd1-827d-b6913bcef64e | ideal | 0.38 | 20.9 | recovered camera height 2.26 m (true 1.81 m); focal length 1284 px (true 1763 px); turns 92 degrees over the sequence |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | ideal | 0.35 | 16.4 | focal length 1284 px (true 1775 px) |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | ideal | 0.21 | 7.0 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1775 px) |
