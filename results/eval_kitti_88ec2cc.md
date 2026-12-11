# Own-speed error vs KITTI OXTS

- git: `88ec2cc`
- run: 2026-12-11T07:00:47+00:00 · `python scripts/eval_kitti.py`
- machine: Apple M5 · 24.0 GB · macOS-26.6.2-arm64-arm-64bit

## Per clip

| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |
|---|---|---|---|---|---|---|
| 2011_09_26_drive_0001 | light=unknown, surface=unknown, road=unknown | 101 | 1.86 | 7.0 % | 6.62 |  |
| 2011_09_26_drive_0002 | light=unknown, surface=unknown, road=unknown | 69 | 2.79 | 8.1 % | 6.93 | road texture tracked on only 58% of steps |
| 2011_09_26_drive_0005 | light=unknown, surface=unknown, road=unknown | 148 | 1.69 | 13.7 % | 6.46 | road texture tracked on only 50% of steps |
| 2011_09_26_drive_0009 | light=unknown, surface=unknown, road=unknown | 452 | 2.27 | 12.2 % | 12.1 |  |
| 2011_09_26_drive_0011 | light=unknown, surface=unknown, road=unknown | 231 | 0.61 | 5.5 % | 4.68 |  |
| 2011_09_26_drive_0013 | light=unknown, surface=unknown, road=unknown | 139 | 1.85 | 6.2 % | 7.18 |  |
| 2011_09_26_drive_0014 | light=unknown, surface=unknown, road=unknown | 315 | 3.11 | 9.5 % | 11.29 |  |
| 2011_09_26_drive_0015 | light=unknown, surface=unknown, road=unknown | 297 | 2.25 | 6.9 % | 7.93 |  |
| 2011_09_26_drive_0017 | light=unknown, surface=unknown, road=unknown | 108 | 0.01 | n/a | 0.02 |  |
| 2011_09_26_drive_0018 | light=unknown, surface=unknown, road=unknown | 269 | 0.62 | 7.9 % | 6.62 |  |

## Summary

| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |
|---|---|---|---|---|
| all | 10 | 1.71 | 7.9 % | 2011_09_26_drive_0005: 13.7 % (road texture tracked on only 50% of steps) |
| light=unknown | 10 | 1.71 | 7.9 % | 2011_09_26_drive_0005: 13.7 % (road texture tracked on only 50% of steps) |
| surface=unknown | 10 | 1.71 | 7.9 % | 2011_09_26_drive_0005: 13.7 % (road texture tracked on only 50% of steps) |
| road=unknown | 10 | 1.71 | 7.9 % | 2011_09_26_drive_0005: 13.7 % (road texture tracked on only 50% of steps) |
