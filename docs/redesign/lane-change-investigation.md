# Why the lane-change sample's car B is about 5 m off (report only, 2026-12-23)

Asked: the lane-change sample's B is 4.3 m off (now 5.2 m with exact clicks); find out why, and stop before changing
pipeline code. Nothing was changed.

## The numbers (exact clicks, seed 1)

B's position error 0.3 s before impact: 5.19 m. Split into along-road and across-road parts over the clip:

| t (s) | range to B (m) | along-road error (m) | across-road error (m) |
|---|---|---|---|
| 2.1 | 22.0 | -0.5 | 4.9 |
| 3.0 | 16.3 | -0.9 | 4.6 |
| 3.9 | 10.7 | -0.6 | 5.2 |
| 4.5 | 7.9 | -0.5 | 5.1 |

Almost all of the error is across the road, and it stays about 5 m from 22 m out to 8 m out: an offset, not a scale
error (a scale or yaw error would grow with range).

## What is right

- The tracker's box for B is clean, never touches the frame edge, and is the right vehicle (one track, 50 frames).
- B's sideways movement is right: 3.4 m in the reconstruction against 3.66 m in the truth (one lane).
- The image agrees with the truth. At 2.0 s B is 3.66 m left of A at 21 m, which should put it about 80 px left of
  centre with this lens; its box centre is 90 px left. At 4.5 s B's box is centred (straight ahead), as in the truth.

## What is wrong

Relative to A, the reconstruction puts B 8.6 m left at 2.0 s (truth 3.7 m) and 5.2 m left at 4.5 s (truth 0 m). A
vehicle the camera sees straight ahead is placed about 5 m to the side. So the shift is between A's reconstructed
position across the road and the point on the ground the camera's centre line hits: where A's own track is put across
this two-lane road (`straight_multilane`, two lanes each way, the clicked lane's left line "unknown"), not where B is
measured in the image.

## Where a fix would go (not done)

In the reconstruction's placement of the camera car across the road (`backend/crashlens/pipeline/reconstruct.py`, the
lateral position of A against the camera's ground point and the lane chosen for it on a multi-lane road). That is
pipeline code, so it waits for Sid. Until then the sample stays off the site (B more than 1 m off).
