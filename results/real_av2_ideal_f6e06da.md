# Real-world measurement accuracy: av2_ideal

Commit `f6e06da` · 2026-12-11T19:46:56+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset av2 --calibration ideal` · 337 s

Sequences (25): 02678d04-cc9f-3148-9f95-1ba66347dff9, 02a00399-3857-444e-8db3-a8f58489c394, 04994d08-156c-3018-9717-ba0e29be8153, 05fa5048-f355-3274-b565-c0ddc547b315, 070bbf42-31d3-3aa9-aca4-c262afc9077d, 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2, 0b5142c1-420b-3fea-9e98-b87327ae22c6, 0b86f508-5df9-4a46-bc59-5b9536dbde9f, 0bae3b5e-417d-3b03-abaa-806b433233b8, 0c3bad78-9f1e-395d-a376-2eb7499229fd, 0fb7276f-ecb5-3e5b-87a8-cc74c709c715, 11ba4e81-c26f-3cd1-827d-b6913bcef64e, 15ec0778-826e-3ed7-9775-54fbf66997f4, 182ba3f7-b89a-36cc-ae40-32a341b0d3e9, 185d3943-dd15-397a-8b2e-69cd86628fb7, 19350c96-623d-4d77-af96-f8c23f00c358, 19f53e16-9f99-3035-9672-7e860f3b0048, 1da4a0aa-22ae-3958-856d-05303de1f576, 1f434d15-8745-3fba-9c3e-ccb026688397, 201fe83b-7dd7-38f4-9d26-7b4a668638a9, 20bcd747-ef60-391a-9f4a-ae99f049c260, 20d47f81-46e8-3adf-a0ca-564fbb5c599d, 20dd185d-b4eb-3024-a17a-b4e5d8b15b65, 214e388e-cbd7-3dde-a204-d2ec42298808, 22052525-4f85-3fe8-9d7d-000a9fffce36

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/ideal_lowconf | 10 | 1.33 | 29.5 | 4.19 | 0.468 (n=740) | 0.537 |
| clean/ideal | 12 | 0.74 | 15.6 | 3.89 | 0.794 (n=4311) | 0.665 |

### Position error, clean/ideal_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 43 | 0.16 | 0.10 | 0.33 | -0.15 | 1.2 | 0.67 | 0.67 | 0.69 |
| 10-20 m | 412 | 3.30 | 2.66 | 6.26 | -2.79 | 16.2 | 1.21 | 1.02 | 2.55 |
| 20-40 m | 1320 | 8.62 | 7.69 | 14.93 | -6.27 | 24.9 | 2.62 | 2.08 | 5.27 |
| 40+ m | 2567 | 25.18 | 19.57 | 53.99 | -23.61 | 34.6 | 5.69 | 4.46 | 13.16 |

### Position error, clean/ideal (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 229 | 0.63 | 0.60 | 1.12 | -0.57 | 6.5 | 0.52 | 0.44 | 0.96 |
| 10-20 m | 1669 | 1.85 | 1.64 | 3.42 | -1.61 | 11.2 | 0.73 | 0.64 | 1.46 |
| 20-40 m | 3619 | 5.89 | 5.14 | 10.35 | -2.85 | 18.3 | 1.27 | 0.65 | 3.40 |
| 40+ m | 5149 | 20.66 | 16.02 | 44.39 | -16.57 | 27.4 | 2.05 | 1.07 | 5.81 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2/clean: the car is in an intersection at this frame
- 1f434d15-8745-3fba-9c3e-ccb026688397/clean: the lane's lines don't come into view near the camera
- 201fe83b-7dd7-38f4-9d26-7b4a668638a9/clean: the lane's lines don't come into view near the camera

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 05fa5048-f355-3274-b565-c0ddc547b315 | ideal_lowconf | 2.99 | 66.1 | road texture/lines tracked on only 54% of steps; recovered camera height 1.02 m (true 1.73 m); focal length 1284 px (true 1781 px) |
| 0b86f508-5df9-4a46-bc59-5b9536dbde9f | ideal | 1.88 | 17.7 | focal length 1284 px (true 1778 px) |
| 0c3bad78-9f1e-395d-a376-2eb7499229fd | ideal_lowconf | 1.80 | 45.9 | recovered camera height 1.22 m (true 1.84 m); focal length 1309 px (true 1775 px); turns 96 degrees over the sequence |
| 20d47f81-46e8-3adf-a0ca-564fbb5c599d | ideal_lowconf | 1.65 | 33.5 | focal length 1297 px (true 1779 px) |
| 15ec0778-826e-3ed7-9775-54fbf66997f4 | ideal_lowconf | 1.65 | 44.6 | recovered camera height 1.17 m (true 1.69 m); focal length 1282 px (true 1763 px); turns 95 degrees over the sequence |
| 214e388e-cbd7-3dde-a204-d2ec42298808 | ideal_lowconf | 1.49 | 18.2 | recovered camera height 1.23 m (true 1.89 m); focal length 2248 px (true 1781 px) |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | ideal | 1.39 | 15.8 | focal length 1284 px (true 1782 px) |
| 02678d04-cc9f-3148-9f95-1ba66347dff9 | ideal_lowconf | 1.20 | 14.0 | recovered camera height 1.58 m (true 1.89 m) |
| 1da4a0aa-22ae-3958-856d-05303de1f576 | ideal | 1.02 | 11.0 | focal length 1284 px (true 1778 px) |
| 19350c96-623d-4d77-af96-f8c23f00c358 | ideal_lowconf | 0.97 | 19.0 | focal length 1284 px (true 1774 px); turns 77 degrees over the sequence |
| 04994d08-156c-3018-9717-ba0e29be8153 | ideal | 0.95 | 18.1 | focal length 1284 px (true 1782 px) |
| 02a00399-3857-444e-8db3-a8f58489c394 | ideal | 0.78 | 17.6 | focal length 1297 px (true 1774 px); turns 90 degrees over the sequence |
| 182ba3f7-b89a-36cc-ae40-32a341b0d3e9 | ideal | 0.73 | 18.4 | recovered camera height 1.81 m (true 2.12 m); focal length 1284 px (true 1765 px) |
| 20bcd747-ef60-391a-9f4a-ae99f049c260 | ideal_lowconf | 0.57 | 19.4 | focal length 1284 px (true 1777 px); turns 102 degrees over the sequence |
| 0fb7276f-ecb5-3e5b-87a8-cc74c709c715 | ideal_lowconf | 0.54 | 28.9 | focal length 1285 px (true 1774 px) |
| 20dd185d-b4eb-3024-a17a-b4e5d8b15b65 | ideal | 0.54 | 9.4 | recovered camera height 2.00 m (true 1.66 m); focal length 1284 px (true 1781 px); turns 219 degrees over the sequence |
| 185d3943-dd15-397a-8b2e-69cd86628fb7 | ideal | 0.50 | 20.9 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1774 px) |
| 22052525-4f85-3fe8-9d7d-000a9fffce36 | ideal | 0.44 | 15.6 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1778 px) |
| 0bae3b5e-417d-3b03-abaa-806b433233b8 | ideal_lowconf | 0.41 | 13.9 | recovered camera height 2.26 m (true 1.79 m); focal length 1284 px (true 1776 px); turns 71 degrees over the sequence |
| 11ba4e81-c26f-3cd1-827d-b6913bcef64e | ideal | 0.31 | 10.5 | recovered camera height 2.24 m (true 1.81 m); focal length 1284 px (true 1763 px); turns 92 degrees over the sequence |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | ideal | 0.25 | 8.2 | focal length 1284 px (true 1775 px) |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | ideal | 0.19 | 3.0 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1775 px) |
