# Why the CI `samples` job fails (stopped here, 2026-12-23)

**Where Linux and the Mac first differ:** frame 0 of every sample clip, at decoding. Both use opencv-python
4.11.0.86, but each platform's wheel bundles its own FFmpeg: avcodec 61.19.100 on the Mac, 59.37.100 on CI's Ubuntu
runner. Every decoded frame differs slightly (mean brightness up to 0.56 of 255; `scripts/decode_fingerprint.py`, CI
artifact `sample-check` from run 51333947289). The detector device is not the cause (CPU and MPS give identical
detections on the Mac), nor is the system ffmpeg on PATH (identical results with and without it).

**What that changes downstream (exact-click samples):**

| Sample | Verdict, caption, fired rules | Abstain note | Tracks |
|---|---|---|---|
| left-turn | same | (none) | differ beyond 5 cm at t = 0 |
| red-light | same | (none) | differ beyond 5 cm at t = 0 |
| rear-end | same | same | differ beyond 5 cm at t = 0 |
| lane-change | same (no verdict) | **differs**: Mac "B was never measured fully inside A's lane, so the cut-in couldn't be established", Linux "no rule had enough measured evidence to apply" | differ |

**Why I stopped:** the cause is a decoding mismatch, which the instructions say to pin, but a sentence the site shows
(lane-change's abstain note) differs between the platforms, which is a STOP case. Nothing was pinned or loosened; the
job still runs and still fails visibly.

**Options for Sid:**
1. Pin the decoder: read video through one fixed FFmpeg on every platform (for example the `imageio-ffmpeg` binary
   the backend already depends on), then regenerate the samples on the Mac. This changes how the pipeline reads video.
2. Generate the shipped samples on Linux (the CI runner) so the check compares like with like.
3. Accept the lane-change difference (it's off the site) and loosen only the track tolerance for the other three.

## Update, CI run 51438538202 (2026-12-23, the exact-click samples)

With the samples re-exported at exact clicks, the Linux run now matches the Mac on everything the site says: status,
caption, the no-verdict note (lane-change included) and the verdict with its fired rules, for all four samples. All
four fail only the numeric track check. Measured from the run's `sample-check` artifact against the shipped scenes:

| Sample | Largest position gap, measured samples | Largest, any sample | Largest speed gap | Sample-kind differences |
|---|---|---|---|---|
| left-turn | A 0.10 m, B 3.16 m | 8.25 m (B, assumed) | 3.50 m/s | 0 |
| red-light | A 0.26 m, B 0.13 m | 0.37 m | 0.25 m/s | 0 |
| rear-end | A 0.93 m, B 1.26 m | 1.56 m | 0.15 m/s | 0 |
| lane-change | A 2.68 m, B 5.57 m | 16.73 m | 5.22 m/s | 49 |

The cause is still the decoder (the same opencv-python wheel bundles avcodec 59.37 on Linux and 61.19 on the Mac).
Two ways forward, both Sid's call: pin one decoder on both platforms (a change to how the pipeline reads video, so it
stopped here), or loosen the check to just above these gaps (about 17 m and 5.3 m/s), which would leave it unable to
catch a real reconstruction change. The job stays red, not skipped. Note that B's error on the site (left-turn
0.74 m) is the Mac's; on Linux the same sample's B is up to 3 m elsewhere.
