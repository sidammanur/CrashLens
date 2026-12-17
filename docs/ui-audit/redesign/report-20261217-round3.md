# Round 3 report, 2026-12-17

Branch `overhaul/3d-replay`, nothing pushed. Commits, oldest first:

| Commit | What |
|---|---|
| `38cd25e` | Earlier cases: only this browser's own uploads (item 3) |
| `67e81c6` | Delete `landing_media.py` and `SourceVideo.tsx`, and the dead test mock (item 4) |
| `7678eed` | Round-2 report: "Deleted in 67e81c6." |
| `22b806a` | Lane-change sample, the eval's calibration-frame choice, a looser lane-entry rule (reverted in `60e2f9e`) |
| `1f51c3f` | Lane-change sample in the viewer; each fact listed once per rule (fixes duplicate React keys) |
| `044dcf2` | UI copy: center, not centre |
| `2d31a52` | Hero still, full-width Samples section, rule stills with deep links, `?sample=`, hidden empty speed chips |
| `aae93ae` | A stricter lane-entry rule (also reverted) and the harness keeping its published order |
| `60e2f9e` | Revert of the lane-entry rule |

## Checks (at `60e2f9e` unless noted)

- `make test`: exit 0, 428 backend (5 skipped), 268 frontend.
- `make e2e`: 4/4 at `2d31a52`. The revert changed only backend fact code, and e2e reads the committed sample files.
- Sweep, 6 runs × 4 samples:
  - 0 wrong driver in every run.
  - left-turn, red-light and rear-end are identical, row by row, to the published `1c85db0` sweep.
  - lane-change abstains in all 6 runs.
- Results files from the `60e2f9e` runs are in `results/`, uncommitted, until you decide on 1 and 2 below. The
  superseded runs (`22b806a`, `aae93ae`) are in `~/CrashLens-backups/superseded-*`.

## Item 1: hero and Samples section

- **Hero:** one column, with a still of the red-light reconstruction (`public/landing/hero-reconstruction.jpg`, made
  from the current sample, not the older render). No live 3D in the hero.
- **Samples (`#samples`):** a full-width section right under the hero. Chips above the viewer; play, speed, scrub,
  Jump to impact, Measurements and the verdict line below.
- **One live 3D canvas:** "What it checks" no longer mounts a second viewer. Each rule shows a still of its
  reconstruction with "See it in the viewer →" (`?sample=<slug>#samples`). The e2e test checks there is exactly one
  canvas on the landing.
- **Deep links:** `?sample=` (and `&mode=`) work on the landing and on `?page=samples`. An unknown slug falls back to
  the first sample, and switching samples updates the address.
- **Speed chips:** A and B chips are hidden until there's a measured value.
- **v8 screenshots:** taken before you asked for no more screenshots. They're uncommitted, in
  `docs/ui-audit/redesign/after-20261217-viewer/v8-*.jpg` (the folder totals 3.0 MB).

## Item 2: lane change, and what went wrong

- **The scenario already existed:** "cut-in", rendered, with truth and expected verdict "B (unsafe lane change,
  § 545.060)", and already in the noise harness, where it always abstained. I promoted it to `samples/lane-change`
  (a copy), so `make eval` runs it.
- **Why it abstained (1): calibration on a bad frame.** The eval's simulated user always calibrates on frame 0. In
  this clip the nearest usable dash start is 12.4 m out, so all four clicks crowd near the horizon: A's speed was off
  by 19 % and A was rebuilt a lane away. The fix: the simulated user picks a frame with a dash start 3–10 m ahead, as
  the calibration screen tells users to. It's kept (`22b806a`): the original three samples keep frame 0 and are
  unchanged.
- **Why it abstained (2): close-range overshoot.** About 5 m from the camera, the reconstruction overshoots B's
  sideways position past A's lane. The lane-change rule then sees B leave A's lane again, and declines.
  - I let "past the far edge" count as entering the lane. That produced B 100 % with § 545.060, but in the noise
    harness it charged the car ahead in rear-ends: clicked/smooth wrong driver 9 → 30 of 3,200.
  - A stricter version (`aae93ae`) didn't fix it: rear-end-drift still went 0 → 9 of 200.
  - Reverted in `60e2f9e`. A test now records why the overshoot can't count.
- **Harness at `60e2f9e`, against the published `fb8a29b` (correct / abstained / wrong of 3,200):**
  - clicked/smooth ×1: 604/2587/9 → 777/2405/18
  - clicked/harsh: 579/2594/27 → 763/2424/13
  - clicked/smooth ×2: 671/2491/38 → 809/2351/40
  - auto rows about the same (+0 to +3 wrong)
  - oracle 1 → 1, low confidence 8 → 9

  The remaining extra wrong drivers are in rear-end-longer-gap (clicked/smooth 0 → 12). That's one of the four
  scenarios whose calibration frame moved (dash 10.9 m out at frame 0). It also improved head-on, red-light-speeding
  and rear-end-weave. Lane-change: about 40/200 correct and 0 wrong in each clicked row.
- **§ 545.051 (center line):** it needs no new scenario. "head-on" and "centre-line-barely" are already rendered, with
  truth and expected verdicts, and in the harness. Promoting one to a viewer sample is the same size as lane change:
  copy, export, still, card link, with no rendering.

## Item 3: where the 40 earlier cases come from

- **Origin:** all 40 are interactive uploads in the local job store (`backend/data/cases`), Nov 21 – Dec 17: 32 of
  your two real clips, 4 of the bridge video, 3 synthetic renders, 1 other. They were made by you and by my earlier
  browser test sessions. Evals, benchmarks and e2e use temporary folders today. The list showed every case in the data
  folder to any browser, which wasn't intended.
- **Fix (`38cd25e`):** "Earlier cases" lists only cases uploaded from this browser (localStorage). Evals, tests,
  benchmarks, other browsers and bundled samples never appear. A fresh browser or a public build has no history and
  makes no request. The existing 40 no longer show anywhere.
- **Cleanup proposal (not done):** back up, then remove the 37 cases that aren't your two local samples or the bridge
  case (327 MB of 343 MB).

## Item 4

- **Grep:** no imports. References were a dead `vi.mock` in `bannedTerms.test.tsx` and mentions in the dated round
  report.
- **Done per your answer:** the mock is removed (same 5 tests), both files are deleted in `67e81c6`, and the report got
  one line.

## Also

- **Duplicate keys:** a fired rule listed a fact twice when two conditions tested it, which gave duplicate React keys
  on the results page. Fixed in `1f51c3f`.
- **Spelling:** "metres" is still British in some UI copy. I didn't change it, since you asked only for center.

## Addendum: decisions applied

**Commits:**
- `exp/calib-frame` `2d09cf4`: the fix plus `docs/exp-calib-frame.md`. Not merged.
- `45e2753`: revert on `overhaul/3d-replay`.
- `55e2b7f`: honest lane-change data, derived abstention notes, `make check-samples`, `docs/tracking-after-main.md`.

**Harness at `45e2753`:**
- It does not reproduce the published `fb8a29b` row by row: 51 of 153 rows differ. clicked/smooth wrong driver is
  6/3,200 (published 9), clicked/harsh 10 (27), clicked ×2 39 (38), oracle 1 (1).
- It is identical on all 153 rows to a run at `7678eed`, the code before this round's lane-change work. So this
  round's net harness effect is zero.
- The drift from `fb8a29b` came from earlier commits between Dec 13 and Dec 17. The likely cause is
  `b62844b`/`1c85db0` (implausible motion marked unreliable), not yet proven by a bisect.
- Run files: `results/fault_noise_45e2753.*` (uncommitted) and `~/CrashLens-backups/lanes-fix-20261217/fault_noise_7678eed.*`.

**Sample consistency:** `make check-samples` failed on lane-change (stale caption) before the replacement. It now
passes for all 4 samples.

**Lane-change on the current code:** it abstains because B already looked inside A's lane when first seen. The
frame-0 calibration rebuilds A a lane off. That's what the site says, not "too close to the camera", which was the
reason under the reverted rule.

**Cleanup:**
- Backup in `~/CrashLens-backups/cases-20261217/`: 37 cases, 4,598 files, 327,483,880 bytes, `diff -rq` clean.
- The 37 cases are removed. Kept: `630ff1d776d7`, `7aea6d3700ba`, `7f7b78ccebb1`.

**Checks at `55e2b7f`:**
- `make test`: exit 0, 426 backend passed, 10 skipped (4 are the sample checks, which run under `make check-samples`), 270 frontend.
- e2e: 4/4.
- `make check-samples`: 4/4.
- Sweep at `60e2f9e`: 0 wrong driver in 24 verdicts. The eval code is unchanged since.
