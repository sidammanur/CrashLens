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

## Raw YUV comparison (CI run 51448674692, 2026-12-23)

Per-frame md5 on the Linux runner vs the Mac, all four clips (960 frames): OpenCV's raw decoder output (Y plane,
CAP_PROP_CONVERT_RGB off) 960/960 identical; PyAV's full YUV planes 960/960 identical; OpenCV's BGR 0/960 identical;
BGR from PyAV YUV through one fixed integer BT.601 converter (crashlens/pipeline/decode.py) 960/960 identical. So the
difference is the colour conversion in OpenCV's bundled FFmpeg (swscale), not decoding.

With the pipeline switched to that decoder (local branch `decode/pipeline-on-pyav`, b594ff4, not pushed), `make eval`
(noise 1.5, seed 1) changes: wrong driver 0/4 both; correct 1 -> 2 (left-turn), abstained 3 -> 2; own-speed MAE
2.87 -> 2.24 mph, median 4.5 % -> 4.0 % (lane-change 18.9 % -> 5.0 %); other car at 20-40 m median 1.77 -> 1.23 m.
These are published (docs/results.md), so per the instruction the change stopped there: the samples were not
regenerated, and the KITTI / AV2 runs (which re-encode frames and read them back as video) were not rerun.

## Decoder switch tried and stopped (2026-12-23)

Approved and run: with the pipeline on decode.py, the exact-click samples (noise 0, seed 1) give wrong driver 0/4, but
left-turn loses its verdict: B's turn measures 29.3 degrees instead of 36.2, so the interrupted-turn rule (more than
half a lane to the left, by 2 sigma) doesn't hold and no left-turn fact is made. A public sample's verdict changing is
the stop case, so the samples were not regenerated, no number was republished, and KITTI / AV2 were not rerun. The
switch is on `decode/pipeline-on-pyav` (pushed); PR #4 carries it and its revert. The CI samples job stays red until
this is decided.

## CPU code paths pinned on x86 (2026-12-24)

Linux runner against Linux runner (different CPU models) gave identical detections but tracks up to 3.1 m apart on
lane-change. Sid traced it to OpenCV's CPU-specific code paths and approved pinning them (a pipeline change; no rule,
fact, threshold or score changed, and the 5 cm check was not loosened). `backend/crashlens/cpu.py` sets
OPENCV_CPU_DISABLE, OPENBLAS_CORETYPE, ATEN_CPU_CAPABILITY and ONEDNN_MAX_CPU_ISA on x86 only, when crashlens is first
imported; if cv2, numpy or torch loaded first it raises instead. Scripts import crashlens first, and
`tests/test_cpu_pin.py` checks that on x86 OpenCV reports AVX2 off and PyTorch runs at AVX2, that loading cv2 first
fails, that ARM is untouched, and that no script imports numpy or cv2 before crashlens. OpenCV prints a warning that
`AVX512_SKX` is an unknown feature name (the list carries both spellings, `AVX512-SKX` and `AVX512_SKX`); it is harmless.

The samples were regenerated from the samples job's fresh run with the settings on (run 51511040646, Intel Xeon
Platinum 8573C): same verdicts, lane-change tracks moved 2.5 m, the others under 9 cm. A Mac run against them: 3 to
16 cm, same verdicts. Samples job runs on the regenerated samples are listed in STATUS.md with each runner's CPU model.
