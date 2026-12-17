# Tracking: after the PR to main

Opened 2026-12-17. Neither item is started; both come after `overhaul/3d-replay` is merged into `main`.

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
