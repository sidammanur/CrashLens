# Real-world measurement accuracy: av2

Commit `dd4c89b` · 2026-12-11T08:28:35+00:00 · Apple M5  GB · `python scripts/eval_real.py --dataset av2` · 36667 s

Sequences (25): 02678d04-cc9f-3148-9f95-1ba66347dff9, 02a00399-3857-444e-8db3-a8f58489c394, 04994d08-156c-3018-9717-ba0e29be8153, 05fa5048-f355-3274-b565-c0ddc547b315, 070bbf42-31d3-3aa9-aca4-c262afc9077d, 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2, 0b5142c1-420b-3fea-9e98-b87327ae22c6, 0b86f508-5df9-4a46-bc59-5b9536dbde9f, 0bae3b5e-417d-3b03-abaa-806b433233b8, 0c3bad78-9f1e-395d-a376-2eb7499229fd, 0fb7276f-ecb5-3e5b-87a8-cc74c709c715, 11ba4e81-c26f-3cd1-827d-b6913bcef64e, 15ec0778-826e-3ed7-9775-54fbf66997f4, 182ba3f7-b89a-36cc-ae40-32a341b0d3e9, 185d3943-dd15-397a-8b2e-69cd86628fb7, 19350c96-623d-4d77-af96-f8c23f00c358, 19f53e16-9f99-3035-9672-7e860f3b0048, 1da4a0aa-22ae-3958-856d-05303de1f576, 1f434d15-8745-3fba-9c3e-ccb026688397, 201fe83b-7dd7-38f4-9d26-7b4a668638a9, 20bcd747-ef60-391a-9f4a-ae99f049c260, 20d47f81-46e8-3adf-a0ca-564fbb5c599d, 20dd185d-b4eb-3024-a17a-b4e5d8b15b65, 214e388e-cbd7-3dde-a204-d2ec42298808, 22052525-4f85-3fe8-9d7d-000a9fffce36

## Summary by variant and calibration

| Variant / calibration | Seqs | Ego speed MAE (m/s) | Ego median % | Other speed MAE (m/s) | Lane accuracy | Recall ≤40 m |
|---|---|---|---|---|---|---|
| clean/oracle | 25 | 1.12 | 13.0 | 4.65 | 0.906 (n=5088) | 0.634 |
| clean/realistic | 3 | 2.53 | 61.5 | 3.71 | 0.600 (n=1725) | 0.679 |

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
| 0-10 m | 56 | 4.43 | 4.79 | 5.71 | -4.43 | 51.0 | 1.50 | 2.11 | 2.67 |
| 10-20 m | 763 | 7.98 | 7.87 | 10.75 | -7.98 | 55.2 | 1.46 | 1.16 | 2.40 |
| 20-40 m | 1099 | 17.56 | 17.30 | 23.42 | -17.56 | 59.3 | 1.41 | 1.23 | 2.23 |
| 40+ m | 1822 | 45.98 | 39.16 | 81.58 | -45.98 | 65.4 | 1.99 | 1.32 | 3.32 |

## Automatic lane corners failed (candidates for hand-placed corners)

- 02678d04-cc9f-3148-9f95-1ba66347dff9/clean: the lines don't meet near the middle of the picture (not this lane)
- 02a00399-3857-444e-8db3-a8f58489c394/clean: the lines don't meet near the middle of the picture (not this lane)
- 04994d08-156c-3018-9717-ba0e29be8153/clean: too little paint on one of the lane lines
- 05fa5048-f355-3274-b565-c0ddc547b315/clean: too little paint on one of the lane lines
- 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2/clean: too little paint on one of the lane lines
- 0b86f508-5df9-4a46-bc59-5b9536dbde9f/clean: the lines don't meet near the middle of the picture (not this lane)
- 0bae3b5e-417d-3b03-abaa-806b433233b8/clean: the lines don't meet near the middle of the picture (not this lane)
- 0c3bad78-9f1e-395d-a376-2eb7499229fd/clean: too little paint on one of the lane lines
- 0fb7276f-ecb5-3e5b-87a8-cc74c709c715/clean: the lines don't meet near the middle of the picture (not this lane)
- 11ba4e81-c26f-3cd1-827d-b6913bcef64e/clean: the lines don't meet near the middle of the picture (not this lane)
- 15ec0778-826e-3ed7-9775-54fbf66997f4/clean: too little paint on one of the lane lines
- 182ba3f7-b89a-36cc-ae40-32a341b0d3e9/clean: the lines don't meet near the middle of the picture (not this lane)
- 185d3943-dd15-397a-8b2e-69cd86628fb7/clean: too little paint on one of the lane lines
- 19350c96-623d-4d77-af96-f8c23f00c358/clean: too little paint on one of the lane lines
- 1da4a0aa-22ae-3958-856d-05303de1f576/clean: the lines don't meet near the middle of the picture (not this lane)
- 1f434d15-8745-3fba-9c3e-ccb026688397/clean: too little paint on one of the lane lines
- 201fe83b-7dd7-38f4-9d26-7b4a668638a9/clean: no painted line segments in the lower half of the picture
- 20bcd747-ef60-391a-9f4a-ae99f049c260/clean: the lines don't meet near the middle of the picture (not this lane)
- 20d47f81-46e8-3adf-a0ca-564fbb5c599d/clean: too little paint on one of the lane lines
- 20dd185d-b4eb-3024-a17a-b4e5d8b15b65/clean: too little paint on one of the lane lines
- 214e388e-cbd7-3dde-a204-d2ec42298808/clean: too little paint on one of the lane lines
- 22052525-4f85-3fe8-9d7d-000a9fffce36/clean: too little paint on one of the lane lines

## Ego speed per sequence (clean video)

| Seq | Mode | MAE m/s | Median % | Reasons |
|---|---|---|---|---|
| 201fe83b-7dd7-38f4-9d26-7b4a668638a9 | oracle | 12.08 | 198.4 | road texture/lines tracked on only 8% of steps; turns 54 degrees over the sequence |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | realistic | 5.53 | 61.0 | focal length 543 px (true 1782 px) |
| 214e388e-cbd7-3dde-a204-d2ec42298808 | oracle | 1.48 | 16.6 | – |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | realistic | 1.45 | 61.5 | recovered camera height 1.19 m (true 1.77 m); focal length 1228 px (true 1775 px) |
| 02678d04-cc9f-3148-9f95-1ba66347dff9 | oracle | 1.14 | 16.1 | – |
| 070bbf42-31d3-3aa9-aca4-c262afc9077d | oracle | 1.09 | 10.0 | – |
| 182ba3f7-b89a-36cc-ae40-32a341b0d3e9 | oracle | 1.08 | 28.7 | – |
| 02a00399-3857-444e-8db3-a8f58489c394 | oracle | 1.03 | 16.8 | turns 90 degrees over the sequence |
| 1da4a0aa-22ae-3958-856d-05303de1f576 | oracle | 0.92 | 12.7 | – |
| 0b86f508-5df9-4a46-bc59-5b9536dbde9f | oracle | 0.87 | 5.7 | – |
| 20dd185d-b4eb-3024-a17a-b4e5d8b15b65 | oracle | 0.68 | 13.7 | turns 219 degrees over the sequence |
| 04994d08-156c-3018-9717-ba0e29be8153 | oracle | 0.67 | 12.5 | – |
| 0bae3b5e-417d-3b03-abaa-806b433233b8 | oracle | 0.66 | 16.7 | turns 71 degrees over the sequence |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | realistic | 0.62 | 80.1 | camera car mostly stopped (median speed under 2 m/s); focal length 543 px (true 1775 px) |
| 0c3bad78-9f1e-395d-a376-2eb7499229fd | oracle | 0.62 | 13.8 | turns 96 degrees over the sequence |
| 20bcd747-ef60-391a-9f4a-ae99f049c260 | oracle | 0.60 | 12.8 | turns 102 degrees over the sequence |
| 15ec0778-826e-3ed7-9775-54fbf66997f4 | oracle | 0.58 | 13.4 | turns 95 degrees over the sequence |
| 19350c96-623d-4d77-af96-f8c23f00c358 | oracle | 0.56 | 7.6 | turns 77 degrees over the sequence |
| 20d47f81-46e8-3adf-a0ca-564fbb5c599d | oracle | 0.54 | 7.7 | – |
| 1f434d15-8745-3fba-9c3e-ccb026688397 | oracle | 0.51 | 13.1 | turns 55 degrees over the sequence |
| 11ba4e81-c26f-3cd1-827d-b6913bcef64e | oracle | 0.47 | 23.3 | turns 92 degrees over the sequence |
| 19f53e16-9f99-3035-9672-7e860f3b0048 | oracle | 0.45 | 10.3 | – |
| 05fa5048-f355-3274-b565-c0ddc547b315 | oracle | 0.43 | 8.1 | – |
| 0aa4e8f5-2f9a-39a1-8f80-c2fdde4405a2 | oracle | 0.38 | 10.0 | turns 82 degrees over the sequence |
| 185d3943-dd15-397a-8b2e-69cd86628fb7 | oracle | 0.36 | 11.5 | camera car mostly stopped (median speed under 2 m/s) |
| 22052525-4f85-3fe8-9d7d-000a9fffce36 | oracle | 0.34 | 14.2 | camera car mostly stopped (median speed under 2 m/s) |
| 0b5142c1-420b-3fea-9e98-b87327ae22c6 | oracle | 0.22 | 9.8 | camera car mostly stopped (median speed under 2 m/s) |
| 0fb7276f-ecb5-3e5b-87a8-cc74c709c715 | oracle | 0.19 | 7.4 | – |
