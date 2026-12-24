# The ±31.7 mph speed error on the red-light sample (report only, 2026-12-23)

Asked: which error model it uses, whether that is right for simulated clicks, whether it is 1 or 2 sigma, and how it
fits with the 16 % on the site. Nothing was changed.

Later the same day the video decoder changed and the site's figure became 16.9 % (`results/real_av2_ideal_jitter3_9dd5d33.md`).
The report below uses the earlier 16.2 % run; its conclusions don't depend on the difference.

## What it is

- Fact F1, `speed_over_limit` for driver A: speed 36.6 mph, limit 35, over 1.6 mph, `over_mph_sigma` 31.73.
- Computed in `backend/crashlens/pipeline/facts.py:597`: `_speed_sigma(actor, v)`. For driver A (the camera car)
  that is `em.ego_speed_sigma(v) = |v| × MODEL["ego_speed_rel_total"]`.
- `ego_speed_rel_total` is 0.8677 in `crashlens/fault/error_model.json`, the KITTI-TEST realistic ("auto") model.
  36.6 × 0.8677 = 31.76 mph, which matches the 31.73 up to rounding of the speed.
- **It is 1 sigma** (the field is documented as 1σ in `error_model.py`). The rules engine requires a numeric condition
  to hold at **2σ** (`MARGIN_SIGMA = 2.0`, `engine.py`), so the speeding rule would need the speed to be about 63 mph
  over the limit before it fires.

## Why that model

- Facts are built inside `em.use(report["calibration_source"])` (`facts.py:550`). Only `"clicked"` selects the
  clicked model (`error_model_clicked.json`, AV2 ideal clicks ±3 px, `ego_speed_rel_total` 0.2021). Anything else
  falls back to the realistic model.
- I reran the red-light sample once (±1.5 px, seed 1, the shipped settings) into a scratch data folder and read its
  reconstruction: `calibration_source = "low_confidence"`, `corners_snapped = 1`, `corners_kept = 0`.
- `reconstruct.calibration_source()` gives `"clicked"` only when the paint score is at least 2 (snapped corners, kept
  clicks at half). On the rendered sample only 1 of the 4 simulated clicks snapped to painted lines, so the case is
  treated as low confidence and gets the realistic model. That is the documented policy ("otherwise ->
  low_confidence (the realistic model, penalised)").

## Is it the right model for simulated clicks?

- By the code's rule, yes: the clicks didn't snap, so the code doesn't trust them as clicks.
- By what the simulated clicks actually measure, no: the clicked model would give 36.6 × 0.2021 = 7.4 mph (1σ).
  The sample's clicks are simulated from the true geometry, so the realistic model overstates this sample's error.
  Why only 1 of 4 snapped on the rendered road (paint contrast or line width in the Blender scenes, or the snap
  radius) is not investigated here.

## How it fits with the 16 % on the site

- The 16 % is a **median** own-speed error: AV2, ideal clicks ±3 px, 16.2 % (n = 1,828), `docs/resume-numbers.md`
  line 40.
- The error model's σ is not a median. It is `hypot(frame-to-frame SD, RMS of per-sequence bias)` from
  `scripts/error_model.py`, which outliers inflate. Even the clicked model's 20.2 % total is above its 16 % median,
  and the realistic model (0.87) comes from KITTI-TEST realistic runs, not from clicks.
- So the two numbers measure different things: the site's figure is a typical (median) error with good clicks; the
  margin is a conservative SD-based error for a calibration the code didn't trust.

## Is it a bug?

Not a coding error: the code does what it documents. It is a questionable outcome of two choices worth your review:
1. the synthetic samples fail the paint-snap test, so they are scored with the realistic model, and
2. the margins use an SD that is several times the median error the site quotes.

**Effect on what the site says:** the results page now says the 1.6 mph difference is "too close to call: the
difference is smaller than the speed measurement's own error". That holds under every model here: 1.6 mph is under
1σ of the clicked model (7.4 mph) and under the 16 % median (5.9 mph at 37 mph). The site doesn't quote 31.7 anywhere,
so no published claim depends on it.
