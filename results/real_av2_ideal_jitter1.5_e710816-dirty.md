# Real-world measurement accuracy: av2_ideal_jitter1.5

Commit `e710816` (dirty) · 2026-12-13T00:27:11+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset av2 --calibration ideal --variants clean --click-jitter 1.5` · 619 s

Sequences (25): 02678d04-cc9f-3148-9f95-1ba66347dff9, 02a00399-3857-444e-8db3-a8f58489c394, 04994d08-156c-3018-9717-ba0e29be8153, 05fa5048-f355-3274-b565-c0ddc547b315, 070bbf42-31d3-3aa9-aca4-c262afc9077d, 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2, 0b5142c1-420b-3fea-9e98-b87327ae22c6, 0b86f508-5df9-4a46-bc59-5b9536dbde9f, 0bae3b5e-417d-3b03-abaa-806b433233b8, 0c3bad78-9f1e-395d-a376-2eb7499229fd, 0fb7276f-ecb5-3e5b-87a8-cc74c709c715, 11ba4e81-c26f-3cd1-827d-b6913bcef64e, 15ec0778-826e-3ed7-9775-54fbf66997f4, 182ba3f7-b89a-36cc-ae40-32a341b0d3e9, 185d3943-dd15-397a-8b2e-69cd86628fb7, 19350c96-623d-4d77-af96-f8c23f00c358, 19f53e16-9f99-3035-9672-7e860f3b0048, 1da4a0aa-22ae-3958-856d-05303de1f576, 1f434d15-8745-3fba-9c3e-ccb026688397, 201fe83b-7dd7-38f4-9d26-7b4a668638a9, 20bcd747-ef60-391a-9f4a-ae99f049c260, 20d47f81-46e8-3adf-a0ca-564fbb5c599d, 20dd185d-b4eb-3024-a17a-b4e5d8b15b65, 214e388e-cbd7-3dde-a204-d2ec42298808, 22052525-4f85-3fe8-9d7d-000a9fffce36

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/ideal_lowconf | 10 | 1.33 | 29.3 | 4.16 | 0.524 (n=741) | 0.538 |
| clean/ideal | 12 | 0.74 | 15.4 | 3.88 | 0.797 (n=4310) | 0.664 |

### Position error, clean/ideal_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 43 | 0.73 | 0.71 | 0.92 | -0.72 | 8.5 | 0.50 | 0.48 | 0.50 |
| 10-20 m | 412 | 3.43 | 2.80 | 6.43 | -2.95 | 17.2 | 1.10 | 0.93 | 2.47 |
| 20-40 m | 1324 | 9.10 | 7.80 | 15.53 | -6.39 | 26.2 | 2.42 | 1.82 | 5.05 |
| 40+ m | 2601 | 26.51 | 21.24 | 54.21 | -24.91 | 36.4 | 5.48 | 4.03 | 12.95 |

### Position error, clean/ideal (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 229 | 0.64 | 0.60 | 1.17 | -0.56 | 6.3 | 0.49 | 0.42 | 1.00 |
| 10-20 m | 1669 | 1.88 | 1.69 | 3.48 | -1.66 | 11.6 | 0.73 | 0.53 | 1.49 |
| 20-40 m | 3618 | 6.08 | 5.31 | 10.98 | -2.75 | 18.6 | 1.42 | 0.73 | 3.90 |
| 40+ m | 5082 | 20.02 | 15.23 | 42.69 | -15.21 | 26.7 | 2.30 | 1.17 | 6.64 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2/clean: the car is in an intersection at this frame
- 1f434d15-8745-3fba-9c3e-ccb026688397/clean: the lane's lines don't come into view near the camera
- 201fe83b-7dd7-38f4-9d26-7b4a668638a9/clean: the lane's lines don't come into view near the camera

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 05fa5048-f355-3274-b565-c0ddc547b315 | ideal_lowconf | 2.90 | 64.8 | road texture/lines tracked on only 52% of steps; recovered camera height 1.03 m (true 1.73 m); focal length 1285 px (true 1781 px) |
| 0c3bad78-9f1e-395d-a376-2eb7499229fd | ideal_lowconf | 1.79 | 46.2 | recovered camera height 1.24 m (true 1.84 m); focal length 1308 px (true 1775 px); turns 96 degrees over the sequence |
| 15ec0778-826e-3ed7-9775-54fbf66997f4 | ideal_lowconf | 1.75 | 47.5 | recovered camera height 1.09 m (true 1.69 m); focal length 1283 px (true 1763 px); turns 95 degrees over the sequence |
| 0b86f508-5df9-4a46-bc59-5b9536dbde9f | ideal | 1.74 | 15.5 | focal length 1284 px (true 1778 px) |
| 20d47f81-46e8-3adf-a0ca-564fbb5c599d | ideal_lowconf | 1.62 | 32.4 | focal length 1313 px (true 1779 px) |
| 214e388e-cbd7-3dde-a204-d2ec42298808 | ideal_lowconf | 1.46 | 18.1 | recovered camera height 1.20 m (true 1.89 m); focal length 2345 px (true 1781 px) |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | ideal | 1.28 | 14.8 | focal length 1284 px (true 1782 px) |
| 02678d04-cc9f-3148-9f95-1ba66347dff9 | ideal_lowconf | 1.21 | 15.0 | focal length 1284 px (true 1781 px) |
| 1da4a0aa-22ae-3958-856d-05303de1f576 | ideal | 1.08 | 14.4 | focal length 1284 px (true 1778 px) |
| 19350c96-623d-4d77-af96-f8c23f00c358 | ideal_lowconf | 0.94 | 19.5 | focal length 1284 px (true 1774 px); turns 77 degrees over the sequence |
| 04994d08-156c-3018-9717-ba0e29be8153 | ideal | 0.92 | 17.7 | focal length 1284 px (true 1782 px) |
| 02a00399-3857-444e-8db3-a8f58489c394 | ideal | 0.78 | 15.8 | focal length 1440 px (true 1774 px); turns 90 degrees over the sequence |
| 182ba3f7-b89a-36cc-ae40-32a341b0d3e9 | ideal | 0.74 | 20.0 | recovered camera height 1.79 m (true 2.12 m); focal length 1284 px (true 1765 px) |
| 20bcd747-ef60-391a-9f4a-ae99f049c260 | ideal_lowconf | 0.66 | 21.0 | focal length 1284 px (true 1777 px); turns 102 degrees over the sequence |
| 20dd185d-b4eb-3024-a17a-b4e5d8b15b65 | ideal | 0.60 | 11.8 | recovered camera height 2.00 m (true 1.66 m); focal length 1284 px (true 1781 px); turns 219 degrees over the sequence |
| 0fb7276f-ecb5-3e5b-87a8-cc74c709c715 | ideal_lowconf | 0.54 | 27.4 | focal length 1284 px (true 1774 px) |
| 185d3943-dd15-397a-8b2e-69cd86628fb7 | ideal | 0.53 | 22.2 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1774 px) |
| 22052525-4f85-3fe8-9d7d-000a9fffce36 | ideal | 0.45 | 15.8 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1778 px) |
| 0bae3b5e-417d-3b03-abaa-806b433233b8 | ideal_lowconf | 0.44 | 13.6 | recovered camera height 2.25 m (true 1.79 m); focal length 1284 px (true 1776 px); turns 71 degrees over the sequence |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | ideal | 0.33 | 10.7 | focal length 1284 px (true 1775 px) |
| 11ba4e81-c26f-3cd1-827d-b6913bcef64e | ideal | 0.30 | 15.8 | recovered camera height 2.23 m (true 1.81 m); focal length 1284 px (true 1763 px); turns 92 degrees over the sequence |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | ideal | 0.21 | 4.5 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1775 px) |
