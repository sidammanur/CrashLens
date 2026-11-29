# Edge cases

Severity: **P0** crash / hang / wrong driver · **P1** silently wrong · P2 UX · P3 nice-to-have.
Decision: FIX · DETECT+ABSTAIN · DOCUMENT. "Tested" means a test in the named file asserts the behaviour; anything
else says "not tested". Only P0 and P1 were worked on; P2 and P3 entries are listed at the end, not started.

## P0 and P1

| ID | Case | Stage | Current behaviour | Desired | Decision | Sev | Test | Status |
|---|---|---|---|---|---|---|---|---|
| A-01 | Corrupt, zero-byte or renamed (non-video) file | upload | Rejected with a plain message (tested) | same | FIX | P0 | `test_ingest.py::test_rejects_empty_file`, `test_rejects_non_video_bytes`, `test_rejects_wrong_extension` | done |
| A-02 | Huge upload (size limit, no memory blowup) | upload | Rejected while streaming and when declared oversize (tested) | same | FIX | P0 | `test_rejects_too_large_while_streaming`, `test_rejects_declared_oversize_before_parsing` | done |
| A-03 | Very long clip (> 60 s) | ingest | Accepted, cropped around the strongest jolt (tested) | same | FIX | P1 | `test_long_video.py` | done |
| A-04 | Impact in the first 5 s or last 2 s | frames | Window clamped to the clip (tested) | same | FIX | P1 | `test_window_times_clamps_and_counts` | done |
| A-05 | Duplicated or frozen frames | own-motion | A repeated frame is unmeasured, not a stop (tested) | same | FIX | P1 | `test_reconstruct.py::test_line_scan_leaves_a_repeated_frame_unmeasured_instead_of_reading_a_stop` | done |
| A-06 | Variable frame rate | frames | Time = frame index / fps; debug-case reports VFR and the timestamp error; not corrected (not tested on VFR footage) | use container timestamps | DETECT | P1 | none | open |
| A-07 | Unicode, spaces or path traversal in the filename | upload | Stored as `original.<ext>` inside the case folder (tested) | same | FIX | P0 | `test_ingest.py::test_unicode_spaces_and_traversal_in_the_upload_filename_are_harmless` | done |
| A-08 | Rotation metadata / portrait phone video | ingest | Not handled (not tested) | rotate, or refuse with a reason | DETECT+ABSTAIN | P1 | none | open |
| A-09 | Broadcast composite, picture-in-picture, blurred side-fill, letterbox | layout | Multi-view refused until cropped to the road camera; crop suggested from panel edges and blurred fill; letterbox crop suggested (tested). A top/bottom split-screen with neither vertical borders nor blur is not detected | same; detect the split-screen case | FIX | P0 | `test_layout.py`, `test_local_regression.py` | done (gap documented) |
| A-10 | Refresh / cancel mid-processing, server restart | backend | A stale running status is reported failed and re-ingest recovers (tested) | same | FIX | P0 | `test_stale_running_status_reported_failed_and_reingest_recovers` | done |
| B-01 | No crash in the clip | impact | No automatic impact; the user must pick one (tested) | same | FIX | P0 | `test_no_impact_clip_gives_null_auto_t` | done |
| B-02 | Visual / audio / user impact times disagree | impact | Combined by fixed rules (tested); disagreement not flagged to the user | flag the disagreement | DETECT | P1 | `test_combine_rules` | partial |
| B-03 | Multiple impacts / chain reaction | impact | Candidate moments listed for the user (UI); later impacts not modelled (not tested) | refuse beyond the first impact | DOCUMENT | P1 | none | open |
| C-01 | High truck / SUV camera mount | camera | Camera-height prior by vehicle type, up to 4 m for box trucks and semis (tested) | same | FIX | P1 | `test_a_high_cab_camera_is_accepted_for_a_semi_but_not_for_a_car` | done |
| C-02 | Rear-facing camera | upload | Upload form asks which way the camera faces; rear-facing footage is refused before anything is stored, with the reason (tested) | support rear cameras (geometry reversed) | DETECT+ABSTAIN | P0 | `test_ingest.py::test_rear_facing_and_uninvolved_camera_footage_are_refused_with_clear_messages`, `UploadScreen.test.tsx` | done (refused) |
| C-03 | Hood, mirrors, dashboard at the frame bottom | own-motion | Hood row masked; corners riding with the camera dropped (tested) | same | FIX | P1 | `test_feature_window_ignores_an_image_fixed_hood_band` | done |
| C-04 | Stationary camera, ego speed near zero | own-motion | Reported as stopped, no invented motion (tested) | same | FIX | P1 | `test_integrator_reports_a_stopped_car_as_stopped`, `test_feature_window_reports_a_stopped_car_as_stopped` | done |
| C-05 | Witness footage (camera car not involved) | upload | Upload form asks whether the camera car was in the crash; if not, refused with the reason (tested) | support two other vehicles | DETECT+ABSTAIN | P0 | same as C-02 | done (refused) |
| D-01 | Wrong click order, bow-tie, near/far swapped | calibration | Rejected or explained live (tested) | same | FIX | P1 | `test_quad_problems_catch_order_and_perspective_mistakes`, `test_calibration_rejected_before_detection_and_with_bad_points` | done |
| D-02 | A corner off the lane paint | calibration | Which corner and why, live and in the report (tested) | same | FIX | P1 | `test_corner_report_names_the_corner_off_the_paint_and_why`, `Pipeline.test.tsx` | done |
| D-03 | Rectangle not one dash cycle long | calibration | Caught only through the overlay-speed check (when the clip has one) and the `debug-case --dashes` render; opt-in overlay rescale (tested) | detect from the dash pattern itself | DETECT | P1 | `test_overlay_check_flags_a_reconstruction_off_by_more_than_15_percent`, `test_overlay_scale_factor_is_bounded_and_needs_enough_readings` | partial |
| D-04 | No lane dashes (pinhole fallback) | calibration | Lens-angle sensitivity reported and costs confidence (tested) | same | FIX | P1 | `test_lens_sensitivity_gives_a_speed_range_only_when_distances_rest_on_the_lens` | done |
| D-05 | Clicks on HiDPI screens, after resize or zoom | UI | Coordinates from the element's on-screen box (by design; not tested) | test it | FIX | P1 | none | open |
| E-01 | Several vehicles could be the other party | B selection | Tap required unless exactly one is plausible; candidates ranked by approach (tested) | same | FIX | P0 | `test_without_a_tap_b_is_auto_picked_only_when_exactly_one_vehicle_is_plausible`, `Pipeline.test.tsx` | done |
| E-02 | Track id / class changes mid-clip (car -> truck) | tracking | Fragments merged into one vehicle (tested) | same | FIX | P1 | `test_a_track_that_changes_id_and_class_mid_clip_is_one_vehicle` | done |
| E-03 | Two similar vehicles swap ids | tracking | Swaps detected from position jumps, size breaks against the growth trend, velocity reversals and colour-histogram changes; the track is split and the segment holding the user's tap is kept; a suspected swap within 2 s of impact without a confirming tap refuses and names the frame (tested) | same | FIX+DETECT | P0 | `test_reconstruct.py::test_an_id_swap_between_two_crossing_cars_is_detected_at_the_swap_frame` and siblings | done |
| E-04 | Other vehicle out of frame at impact | B selection | Not auto-picked; tap required (tested) | same | FIX | P1 | `test_without_a_tap_b_is_auto_picked_only_when_exactly_one_vehicle_is_plausible` | done |
| F-01 | Green arrow vs solid green on a left turn | rules | Arrow is an exception to the left-turn rule (tested) | same | FIX | P1 | `test_green_arrow_exception_blocks_left_turn_yield` | done |
| F-02 | Light out of frame at the stop line | signals | State stays unknown, never assumed (persistence rule; not tested on its own) | same, tested | FIX | P1 | none | partial |
| F-03 | Brake lights / red cars read as a red light | signals | Only traffic_light detections; any such box overlapping a vehicle box by > 30 % is ignored; at or below the horizon is ignored (tested: taillights and a red car at a green light give no red) | same; test on real clips | FIX | P0 | `test_taillights_and_a_red_car_never_read_as_a_red_light` | done (synthetic) |
| G-01 | Crossing the centre line into oncoming traffic | facts / rules | Left-of-centre rule from § 545.051 when the user marks the centre line (tested: crossing, completed pass, obstruction claim) | same | FIX | P0 | `test_pipeline_r2.py::test_crossing_the_centre_line_into_oncoming_traffic_charges_that_driver` and siblings | done |
| G-02 | More than 2 lanes per direction | template | Template assumes 2; no per-frame lane assignment (not tested) | lane count from the user | DOCUMENT | P1 | none | open |
| G-03 | Curves (homography assumes straight lines) | reconstruction | Not detected (not tested) | detect lane-line curvature, lower confidence | DETECT | P1 | none | open |
| H-01 | Bridge structure, evenly spaced shadows | own-motion | Never aliased to a stop: correct or unmeasured (tested) | same | FIX | P1 | `test_feature_window_never_aliases_periodic_shadows_to_a_stop` | done |
| H-02 | Night, rain, fog, glare | all | Untested; listed under Limitations | measure | DOCUMENT | P1 | none | open |
| I-01 | Runs of false zero speed readings | own-motion | Robust bounded-acceleration fit (tested) | same | FIX | P0 | `test_integrator_does_not_latch_onto_zero_readings` | done |
| I-02 | Footprints far apart at the confirmed impact | reconstruction | Reported as a reconstruction failure, confidence -0.25 (tested) | same | FIX | P1 | `test_footprints_far_apart_at_the_confirmed_impact_are_a_reconstruction_failure` | done |
| I-03 | Physically absurd speeds or teleports | reconstruction | Own speed bounded at ~1 g (tested); the other vehicle relies on the Kalman filter (not tested) | bound B too | FIX | P1 | integrator tests | partial |
| I-04 | Left/right mirroring through to the 3D viewer | reconstruction / UI | No mirroring, pixels to viewer (tested) | same | FIX | P0 | `test_an_oncoming_vehicle_in_the_left_lane_stays_on_the_left_heading_toward_us`, `track.test.ts` | done |
| J-01 | One weak rule normalising to 100 % | engine | Secondary rules alone never produce a split (tested) | same | FIX | P0 | `test_secondary_rules_alone_never_produce_a_split` | done |
| J-02 | Both or neither driver violating | engine | Insufficient evidence, never a made-up 50/50 (tested) | same | FIX | P0 | `test_insufficient_evidence_is_not_a_fake_5050` | done |
| J-03 | Confidence NaN, below 0 or above 1 | facts | Rejected at the schema (tested) | same | FIX | P0 | `test_a_nan_or_out_of_range_confidence_is_rejected_at_the_boundary` | done |
| J-04 | Percentages summing to 100 | engine | Tested | same | FIX | P1 | `test_a_split_always_sums_to_100_percent` | done |
| J-05 | Speeding with no posted limit | facts | No fact invented; an overlay limit is used only when read by consensus (tested) | same | FIX | P1 | `test_no_posted_limit_means_no_speeding_fact_is_invented`, overlay tests | done |
| J-06 | Three or more vehicles involved | reconstruction | A third tracked vehicle within 2 m of the other vehicle, or directly ahead of the camera car within 3 m, just before contact refuses the case: "multi-vehicle crashes aren't supported yet" (tested on the decision; the bridge clip with nearby traffic is not refused) | support them | DETECT+ABSTAIN | P0 | `test_a_third_vehicle_in_near_contact_at_the_impact_is_flagged` | done (refused) |
| K-01 | Dispute pushing confidence outside 0-1 | disputes | Non-finite values rejected, contributions clamped (tested) | same | FIX | P1 | `test_non_finite_numbers_rejected` | done |
| K-02 | A claimed statutory exception | disputes | Lowers confidence by at most half, never replaces the measurement (tested) | same | FIX | P1 | `test_an_obstruction_claim_lowers_the_charge_but_never_moves_fault_to_the_other_driver` | done |
| M-01 | Case stuck "processing" after a crash | backend | Reported failed after a stale period, retry allowed (tested) | same | FIX | P0 | `test_stale_running_status_reported_failed_and_reingest_recovers` | done |
| M-02 | Concurrent confirms on one case | backend | Exactly one wins (tested) | same | FIX | P0 | `test_concurrent_confirms_exactly_one_wins` | done |
| M-03 | Concurrent uploads (SQLite, YOLO / MPS thread safety) | backend | Heavy jobs run one at a time in arrival order with a 'queued' status (refreshed every 30 s, stale after a restart); SQLite in WAL mode (tested: two simultaneous uploads never overlap and both finish) | same | FIX | P0 | `test_two_simultaneous_uploads_are_queued_and_both_finish`, `test_sqlite_uses_write_ahead_logging` | done |
| N-01 | SHA-256 of the raw upload before processing | ingest | Tested | same | FIX | P0 | `test_upload_hashes_raw_bytes_and_runs_ingest` | done |
| N-02 | Abstentions explained specifically | verdict | "Why no rule fired" per rule and driver (tested) | same | FIX | P1 | `test_every_rule_and_driver_gets_a_specific_reason`, `App.test.tsx` | done |

| T-01 | Invented pre-impact trajectory: a vehicle not yet detected (or in a long gap) drawn on a straight diagonal toward the other car | reconstruction / replay | Seen on every clip, incl. case 9dcb2c13cac3 (B starts off the road, top left); no test | hidden or a lane-following ghost before first detection; short gaps lane-aware and dashed; never a diagonal | FIX | P0 | (to add) `test_a_late_vehicle_is_not_drawn_before_it_is_seen`, `test_a_mid_track_gap_stays_in_the_lane` | open |
| T-02 | Facts computed from non-measured samples (case 9dcb2c13cac3: left_of_center B 1.6 m over at impact, 0.5 s) | facts | Facts read the smoothed / extrapolated track without knowing which samples were measured; no test | facts use only MEASURED samples and INTERPOLATED ones from gaps <= 0.3 s | FIX | P0 | (to add) `test_facts_never_use_assumed_samples`, local regression on 9dcb2c13cac3 | open |
| T-03 | Overconfident split from one weak rule (case 9dcb2c13cac3: B 100 %, range 100-100 %, one rule worth +0.19, lateral sigma 0.58 m) | engine | Any single primary rule normalises to 100 % with a zero-width range; no test | minimum evidence for a hard split; range from re-scoring with key facts at +-1 / 2 sigma; no zero-width range unless supported | FIX | P1 | (to add) `test_one_weak_rule_never_gives_a_100_0_split_with_a_zero_width_range` | open |
| T-04 | Overlay disagreement flag not shown (case 9dcb2c13cac3: A 41 mph before impact vs overlay ~35 mph, ~17 %) | report / UI | Flag computed over the whole pre-impact clip vs per-sample overlay; not shown in the UI; no test | same time window on both sides; flag visible in the UI and the report | FIX | P1 | (to add) `test_overlay_check_uses_matching_windows`, UI test | open |
| T-05 | Road template too short or narrow: vehicle positions fall outside the drawn road | replay | Fixed-size template; no test | template covers every vehicle position with margin | FIX | P2 | (to add) | open |

**Open P0s:** none. C-02, C-05 and J-06 are handled by refusing with a reason (supporting them is future work);
F-03 is tested on synthetic detections only.

## P2 and P3 (not started, by instruction)

Upload: HEVC / AV1 / ProRes and container variety, 4K and very low resolution, very short clips, no audio or music,
loop-recording splits, duplicate uploads. Impact: potholes and slams causing false jolts, very low-speed impacts,
camera knocked loose. Camera: extreme fisheye, tilted or rolled mounts, handheld phones, wipers and reflections.
Calibration: faded paint, nonstandard dash spacing, the camera turning after frame 1. Detection: motorcycles,
bicycles, pedestrians, buses and articulated trucks, parked targets, reversing vehicles, reflections detected as
vehicles. Signals: multiple signal heads, pedestrian signals, LED flicker, yellow duration, flashing and dark signals,
right on red, four-way-stop order, yield / merge / school / construction signs. Lanes: straddling, turn lanes,
two-way centre turn lanes, merges and ramps, lane splits, divided highways and wrong-way drivers, roundabouts, U-turns,
parking lots. Environment: hills and crests, banked curves, snow, tunnels, moving shadows, featureless asphalt.
Reconstruction: Kalman divergence, very short tracks, per-class dimensions, unit mix-ups in the posted limit, crash type
flipping at angle boundaries, configurable reaction time and friction. Engine: uncertainty range crossing 50 %,
brake-checks, animals and debris, swerving for a third party, emergency vehicles, school and construction zones.
Disputes: stacked and contradictory disputes, disputes on facts no rule uses. Frontend: video / 3D desync, camera modes
when a vehicle leaves, overlapping labels, mobile, no WebGL, keyboard scrubbing. Backend: disk full, 4K timeouts.
Report: disclaimer on exports.
