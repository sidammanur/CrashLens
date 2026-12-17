# Tracking: after the PR to main

Opened 2026-12-17. None is started; all come after `overhaul/3d-replay` is merged into `main`.

## P0. Rear-end scenarios: the car ahead is wrongly charged with an unsafe lane change

**What.** In the noise harness, the only extra wrong-driver trials in the current figures charge B, the car ahead in
a rear-end, under `unsafe_lane_change`. They come from world-coordinate noise (range-dependent calibration bias)
that makes B look as if it left and re-entered A's lane just before the impact. None is labelled low confidence. It
is published as a known limitation in the README and on the How it works page: up to 10 of 200 trials at 1× noise
and up to 16 of 200 at 2×.

**The 9 rows to reduce** (wrong driver of 200, current snapshot `backend/tests/snapshots/fault_noise_rows.json`):
- rear-end-drift: auto/harsh 3, auto/smooth ×2 2, clicked/smooth ×2 5
- rear-end-longer-gap: auto/harsh 2, clicked/smooth ×2 10
- rear-end: low_confidence/smooth 7
- the "all" rows they feed: auto/harsh 47, auto/smooth ×2 49, clicked/smooth ×2 39

The heaviest rear-end rows overall: rear-end clicked/smooth ×2 16, clicked/harsh 10, clicked/smooth 6.

**The fix must:**
1. reduce wrong driver on those 9 rows;
2. not raise wrong driver, or lower correct, on any other row (`make check-harness`, then a reviewed diff of the
   snapshot);
3. update the snapshot only as a deliberate, reviewed change (`backend/scripts/harness_snapshot.py --update`, with
   the row diff in the commit message), and re-publish the README, How it works, landing, `resume-numbers.md` and
   `CHANGELOG.md` figures from that run.

**Already tried (don't repeat):** loosening or tightening the lane-entry test in `facts.lane_entry_margin` (`22b806a`,
`aae93ae`, reverted in `60e2f9e`); the calibration-frame choice (branch `exp/calib-frame`). Both raised these rows.

**Likely approach.**
- Require the lane change to be consistent across independent cues before it can charge: B's heading turning
  toward the line over at least ~0.5 s, and its lateral motion not explained by the range-dependent bias the error
  model predicts (`fault/error_model.py`).
- Or use the paint-based lane position (`pipeline/lanepos.py`, built but off where paint is rare) where paint is
  visible.
- The harness keeps per-trial examples of these trials (`results/fault_noise_45e2753.json`, `examples`) to start from.

**Size.** About 2-3 focused days:
- half a day characterising the trials from the kept examples;
- 1-1.5 days on the fact-extraction change, with unit tests on the rear-end and cut-in truths (as in
  `tests/test_pipeline_r2.py`);
- half a day of harness iterations (about 6 minutes per run, likely 8-15 runs);
- the reviewed snapshot update and re-publication.

Risk: a fix strict enough to stop these charges may also stop real cut-ins (the lane-change sample already
abstains, item 1).

## 1. A car close to the camera: its sideways position overshoots

**Symptom.** In the rendered lane-change sample (`samples/lane-change`, the expanded cut-in render), B cuts into A's
lane and is rear-ended.
- The reconstruction follows B's crossing within about 0.2 m until B is about 10 m ahead.
- Closer than that it overshoots: at 4.5 m, B is rebuilt 1.6 m past A's lane centre, on the far side.
- So the lane-change fact sees B leave A's lane again before the impact. The rule's causation check
  (`lane_entry_margin`: the changer must be inside the other car's lane on its last measured sample) fails.
- The sample abstains instead of charging B under § 545.060.

**What not to do.** Letting "past the far edge" count as entering the lane was tried and reverted (`22b806a`,
`aae93ae`, reverted in `60e2f9e`):
- Under the noise harness, range-dependent calibration bias makes the car ahead in a rear-end look like it crossed
  A's lane the same way, and B was charged.
- clicked/smooth wrong driver went 9 → 30 of 3,200; rear-end-drift went 0 → 9 of 200.
- The fix has to be in the reconstruction, not in the rule.

**Likely causes to check.**
- B's box near the bottom of the frame: clipped by the frame edge or the hood, so the bottom-centre point the
  position comes from moves sideways.
- The close-range lateral error the error model assumes, against what the renders show.

**Done when:**
- the lane-change sample (±1.5 px, seeds 1-3) reaches B, § 545.060, without changing the rule;
- the noise harness shows wrong driver at or below the published figures on every row;
- the three README samples are unchanged.

**Related:** the calibration-frame experiment (branch `exp/calib-frame`, `docs/exp-calib-frame.md`) fixes the
lane-change sample's far-away calibration clicks, but raises wrong driver on rear-end-longer-gap. Its note lists what
it needs.

## 2. A § 545.051 (left of center) sample

**What exists.**
- Two rendered scenarios with truth and an expected verdict for § 545.051 are already in the expanded set and the
  noise harness: `head-on` (an oncoming car crosses the center line) and `centre-line-barely` (just over it).
- No new rendering is needed.

**The work** (the same size as the lane-change sample):
1. Copy one to `samples/<name>` so `make eval` runs it.
2. Run the sweep and check wrong driver stays 0.
3. Export it for the viewer (`scripts/sample_viewer.py --add`).
4. Make its still for the "What it checks" card.
5. Link card 04's center-line half to it.

Its result must be shown as the code produces it: a verdict, or an honest abstention. The sample-consistency check
(`make check-samples`) enforces that.
