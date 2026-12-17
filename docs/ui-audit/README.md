# UI copy audit: before and after

The later design B redesign (every screen at 1440 and 390, and the anti-vibe-coded checklist item by item) is in
[`redesign/checklist.md`](redesign/checklist.md); the two design directions it was chosen from are in
[`redesign/mockups/`](redesign/mockups/README.md).

Screens with changed copy, captured 2026-12-11 on a side copy of the app (Vite on :5199 with `CRASHLENS_API_PORT=8011`,
API on :8011 with a temporary data folder). "Before" is commit `0d32a01` (frontend and backend); "after" is this round's
plain-language copy (`e5f031a` plus the two small fixes committed with these images). JPEG copies at 1400 px wide; the full-size PNGs are kept out of git.

| # | Screen | What changed |
|---|---|---|
| 01 | Upload | footer links to Credits & licenses and How CrashLens works |
| 02 | Results (demo case) | rule cards and facts in sentences with the key numbers; no fact IDs or field dumps |
| 03 | Results, all sections open | "How every rule was checked" in plain reasons; collapsed Technical details holds the raw values (after only) |
| 04 | Processing: reading the video | stage names |
| 05 | Confirm impact | footer |
| 06 | Processing: finding vehicles | "Finding vehicles" (was "Detecting vehicles and traffic lights (YOLO11 + ByteTrack)") |
| 07 | Calibration | footer (copy unchanged) |
| 08 | Processing: rebuilding the scene | "Measuring the road" / "Working out speeds and positions" / "Rebuilding the scene" |
| 09 | Results, bad calibration (insufficient evidence) | plain rule reasons, plain warnings with the next step, "How reliable the rebuilt scene is" |
| 10 | Upload refused | "This file couldn't be opened as a video. Export it again…" (was "400 Not a readable video: OpenCV could not open…") |
| 11 | Credits & licenses | new page (after only) |
| 12 | How CrashLens works | new page (after only) |

Case 09 is the left-turn sample with the calibration corners left at their defaults, so it shows the warnings and the
insufficient-evidence path on purpose.

## Calibration screen layout (2026-12-12)

Same side copy of the app (synthetic intersection case, corners left at the defaults so the per-corner reasons show;
corner 1 kept with "Keep my click", drawn amber). The steps stay under the top bar, the picture and the frame
scrubber are fixed, and only the right panel scrolls (Lane lines with each corner's status, Road setup, Other vehicle
(B)), with "Reconstruct the crash" always visible at its foot.

| # | Width | File |
|---|---|---|
| 13 | 1440 px | `after/13-calibration-1440.jpg` |
| 14 | 1280 px | `after/14-calibration-1280.jpg` |
| 15 | 1024 px | `after/15-calibration-1024.jpg` |
