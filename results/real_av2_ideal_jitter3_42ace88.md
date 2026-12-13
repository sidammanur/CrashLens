# Real-world measurement accuracy: av2_ideal_jitter3

Commit `42ace88` · 2026-12-13T03:17:33+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset av2 --calibration ideal --variants clean --click-jitter 3` · 335 s

Sequences (25): 02678d04-cc9f-3148-9f95-1ba66347dff9, 02a00399-3857-444e-8db3-a8f58489c394, 04994d08-156c-3018-9717-ba0e29be8153, 05fa5048-f355-3274-b565-c0ddc547b315, 070bbf42-31d3-3aa9-aca4-c262afc9077d, 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2, 0b5142c1-420b-3fea-9e98-b87327ae22c6, 0b86f508-5df9-4a46-bc59-5b9536dbde9f, 0bae3b5e-417d-3b03-abaa-806b433233b8, 0c3bad78-9f1e-395d-a376-2eb7499229fd, 0fb7276f-ecb5-3e5b-87a8-cc74c709c715, 11ba4e81-c26f-3cd1-827d-b6913bcef64e, 15ec0778-826e-3ed7-9775-54fbf66997f4, 182ba3f7-b89a-36cc-ae40-32a341b0d3e9, 185d3943-dd15-397a-8b2e-69cd86628fb7, 19350c96-623d-4d77-af96-f8c23f00c358, 19f53e16-9f99-3035-9672-7e860f3b0048, 1da4a0aa-22ae-3958-856d-05303de1f576, 1f434d15-8745-3fba-9c3e-ccb026688397, 201fe83b-7dd7-38f4-9d26-7b4a668638a9, 20bcd747-ef60-391a-9f4a-ae99f049c260, 20d47f81-46e8-3adf-a0ca-564fbb5c599d, 20dd185d-b4eb-3024-a17a-b4e5d8b15b65, 214e388e-cbd7-3dde-a204-d2ec42298808, 22052525-4f85-3fe8-9d7d-000a9fffce36

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/ideal_lowconf | 10 | 1.37 | 30.5 | 3.92 | 0.573 (n=742) | 0.539 |
| clean/ideal | 12 | 0.77 | 16.2 | 3.79 | 0.774 (n=4303) | 0.664 |

### Position error, clean/ideal_lowconf (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 43 | 0.74 | 0.72 | 0.92 | -0.73 | 8.6 | 0.64 | 0.62 | 0.65 |
| 10-20 m | 412 | 3.49 | 2.92 | 6.57 | -3.04 | 18.1 | 0.99 | 0.70 | 2.42 |
| 20-40 m | 1328 | 9.14 | 7.67 | 15.81 | -6.60 | 27.9 | 2.21 | 1.61 | 4.78 |
| 40+ m | 2613 | 27.07 | 21.55 | 54.59 | -26.31 | 37.5 | 5.46 | 3.91 | 12.74 |

### Position error, clean/ideal (smoothed track; |error| in m, % of range)

| Range | n | Long. MAE | Long. median | Long. p90 | Long. bias | Long. median % | Lat. MAE | Lat. median | Lat. p90 |
|---|---|---|---|---|---|---|---|---|---|
| 0-10 m | 229 | 0.65 | 0.56 | 1.21 | -0.57 | 6.3 | 0.49 | 0.40 | 1.15 |
| 10-20 m | 1669 | 1.88 | 1.75 | 3.54 | -1.67 | 11.5 | 0.75 | 0.59 | 1.64 |
| 20-40 m | 3611 | 6.42 | 5.59 | 11.55 | -2.69 | 19.4 | 1.61 | 0.75 | 4.25 |
| 40+ m | 4954 | 20.41 | 15.33 | 43.69 | -15.43 | 27.9 | 2.55 | 1.28 | 7.13 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2/clean: the car is in an intersection at this frame
- 1f434d15-8745-3fba-9c3e-ccb026688397/clean: the lane's lines don't come into view near the camera
- 201fe83b-7dd7-38f4-9d26-7b4a668638a9/clean: the lane's lines don't come into view near the camera

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 05fa5048-f355-3274-b565-c0ddc547b315 | ideal_lowconf | 2.72 | 61.2 | road texture/lines tracked on only 52% of steps; recovered camera height 1.04 m (true 1.73 m); focal length 1291 px (true 1781 px) |
| 15ec0778-826e-3ed7-9775-54fbf66997f4 | ideal_lowconf | 1.88 | 51.8 | recovered camera height 1.01 m (true 1.69 m); focal length 1285 px (true 1763 px); turns 95 degrees over the sequence |
| 0c3bad78-9f1e-395d-a376-2eb7499229fd | ideal_lowconf | 1.86 | 48.0 | recovered camera height 1.41 m (true 1.84 m); focal length 943 px (true 1775 px); turns 96 degrees over the sequence |
| 20d47f81-46e8-3adf-a0ca-564fbb5c599d | ideal_lowconf | 1.70 | 33.6 | focal length 1331 px (true 1779 px) |
| 0b86f508-5df9-4a46-bc59-5b9536dbde9f | ideal | 1.66 | 15.4 | focal length 1284 px (true 1778 px) |
| 214e388e-cbd7-3dde-a204-d2ec42298808 | ideal_lowconf | 1.40 | 18.0 | recovered camera height 1.02 m (true 1.89 m); focal length 3174 px (true 1781 px) |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | ideal | 1.32 | 14.2 | focal length 1284 px (true 1782 px) |
| 02678d04-cc9f-3148-9f95-1ba66347dff9 | ideal_lowconf | 1.31 | 15.9 | focal length 1284 px (true 1781 px) |
| 1da4a0aa-22ae-3958-856d-05303de1f576 | ideal | 1.05 | 14.2 | focal length 1284 px (true 1778 px) |
| 02a00399-3857-444e-8db3-a8f58489c394 | ideal | 1.02 | 21.3 | focal length 1270 px (true 1774 px); turns 90 degrees over the sequence |
| 19350c96-623d-4d77-af96-f8c23f00c358 | ideal_lowconf | 1.00 | 19.7 | focal length 1284 px (true 1774 px); turns 77 degrees over the sequence |
| 04994d08-156c-3018-9717-ba0e29be8153 | ideal | 0.93 | 18.2 | focal length 1284 px (true 1782 px) |
| 20bcd747-ef60-391a-9f4a-ae99f049c260 | ideal_lowconf | 0.83 | 25.1 | focal length 1284 px (true 1777 px); turns 102 degrees over the sequence |
| 182ba3f7-b89a-36cc-ae40-32a341b0d3e9 | ideal | 0.70 | 18.7 | recovered camera height 1.82 m (true 2.12 m); focal length 1284 px (true 1765 px) |
| 20dd185d-b4eb-3024-a17a-b4e5d8b15b65 | ideal | 0.66 | 11.9 | recovered camera height 1.99 m (true 1.66 m); focal length 1284 px (true 1781 px); turns 219 degrees over the sequence |
| 185d3943-dd15-397a-8b2e-69cd86628fb7 | ideal | 0.52 | 21.1 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1774 px) |
| 0fb7276f-ecb5-3e5b-87a8-cc74c709c715 | ideal_lowconf | 0.52 | 27.1 | focal length 1284 px (true 1774 px) |
| 22052525-4f85-3fe8-9d7d-000a9fffce36 | ideal | 0.46 | 16.8 | camera car mostly stopped (median speed under 2 m/s); focal length 1284 px (true 1778 px) |
| 0bae3b5e-417d-3b03-abaa-806b433233b8 | ideal_lowconf | 0.46 | 16.5 | recovered camera height 2.20 m (true 1.79 m); focal length 1284 px (true 1776 px); turns 71 degrees over the sequence |
| 11ba4e81-c26f-3cd1-827d-b6913bcef64e | ideal | 0.36 | 20.0 | recovered camera height 2.26 m (true 1.81 m); focal length 1284 px (true 1763 px); turns 92 degrees over the sequence |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | ideal | 0.33 | 12.9 | focal length 1284 px (true 1775 px) |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | ideal | 0.20 | 7.2 | camera car mostly stopped (median speed under 2 m/s); recovered camera height 2.13 m (true 1.81 m); focal length 1284 px (true 1775 px) |
